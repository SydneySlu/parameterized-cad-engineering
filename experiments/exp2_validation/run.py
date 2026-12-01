"""Execute the public benchmark inputs and lock the resulting observations."""

import argparse
import importlib.metadata
import platform
import subprocess
import sys
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns, sleep
from uuid import uuid4

from .assets import MANIFEST, load
from .events import Journal
from .io import DATA, ROOT, artifact, decode, digest, encode, failure, frozen_file, ledger, validators, write
from .isolation import worker_options


class WorkerFailure(RuntimeError):
    def __init__(self, report):
        super().__init__(report["message"])
        self.stage = report["stage"]
        self.error_type = report["error_type"]


def output_directory(path):
    path = path.resolve()
    if path.is_relative_to(ROOT) and not path.is_relative_to(ROOT / "work/stage4"):
        raise ValueError("Output must be outside the repository or under work/stage4")
    path.mkdir(parents=True, exist_ok=True)
    if any(path.iterdir()):
        raise ValueError("Output directory must be empty")
    return path


def environment_record():
    return {"platform": platform.system(), "machine": platform.machine(),
            "python": platform.python_version(),
            "distributions": {name: importlib.metadata.version(name)
                              for name in ("cadquery", "cadquery-ocp", "numpy", "jsonschema")}}


def _aggregate(statuses):
    return next((status for status in ("fail", "unverifiable") if status in statuses), "pass")


def _check_status(report, geometry_only=False):
    return _aggregate([value["status"] for value in report["requirements"].values()
                       if not geometry_only or value["domain"] == "geometry"])


@contextmanager
def launch(mode, directory, *, readable=()):
    directory.mkdir()
    command, options = worker_options(directory, readable)
    with (directory / "worker.log").open("wb") as log, subprocess.Popen(
        [*command, "-m", "experiments.exp2_validation.worker", mode, str(directory)],
        stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT, **options,
    ) as process:
        try:
            yield process
        finally:
            if process.poll() is None:
                process.stdin.close()
                try:
                    process.wait(timeout=0.5)
                except subprocess.TimeoutExpired:
                    process.kill()
            process.wait()


def _run_worker(mode, task, directory, deadline, journal, item, condition, deformation_id, process):
    directory.mkdir()
    write(directory / "input.json", encode(task))
    actions = directory / "actions.jsonl"
    try:
        done = directory / "done"
        process.stdin.write(directory.name.encode("ascii") + b"\n")
        process.stdin.flush()
        while not done.exists() and process.poll() is None and perf_counter_ns() < deadline:
            sleep(0.005)
        if not done.exists():
            if (exit_code := process.poll()) is None:
                process.kill()
                process.wait()
                raise subprocess.TimeoutExpired(mode, 0)
            raise WorkerFailure({"stage": "build" if mode == "build" else "measurement",
                                 "error_type": "WorkerExit",
                                 "message": f"Worker exited with status {exit_code}"})
        if done.read_bytes() != b"0":
            error = directory / "error.json"
            if error.exists():
                raise WorkerFailure(decode(error.read_bytes()))
            raise WorkerFailure({"stage": "build" if mode == "build" else "measurement",
                                 "error_type": "WorkerExit",
                                 "message": "Worker returned an error without a report"})
        return decode((directory / "result.json").read_bytes())
    finally:
        if actions.exists():
            previous_elapsed = 0
            for line in actions.read_bytes().splitlines():
                action = decode(line)
                elapsed = action["elapsed_ns"]
                journal.event(item, condition, action["stage"], "running",
                              evidence_id=str(uuid4()), count=action["count"],
                              elapsed_ns=elapsed - previous_elapsed, wall_time=action["wall_time"],
                              deformation_id=deformation_id)
                previous_elapsed = elapsed


def _sample(out, item, candidate, requirements, conf, refs, journal, publications, worker, force_timeout):
    from cadv2.verification import compare_deformation

    conditions = item["conditions"]
    sample = item["sample_id"]
    started = perf_counter_ns()
    deadline = started + item["timeout_seconds"] * 1_000_000_000
    deformation = requirements["deformation"] if requirements else None
    deformation_id = deformation["id"] if deformation else None
    states = {}
    terminated = set()

    def publish(role, leaf, raw):
        path = f"samples/{sample}/{leaf}"
        row = artifact(role, path, raw)
        write(out / path, raw)
        publications.append(row)
        return row

    def terminal(condition, status, began, reason=None, outputs=()):
        journal.event(item, condition, "terminal", status, reason=reason, outputs=outputs,
                      elapsed_ns=perf_counter_ns() - began,
                      deformation_id=deformation_id if condition == "ABC" else None)
        terminated.add(condition)

    condition = conditions[0]
    began = started
    phase = "build"
    try:
        with TemporaryDirectory(prefix="phase4-worker-") as scratch, ExitStack() as processes:
            root = Path(scratch).resolve()
            geometry_root = root / "geometry"
            geometry_root.mkdir()
            builder = processes.enter_context(worker("build", root / "build"))
            checker = None if condition == "RULE" or force_timeout else processes.enter_context(
                worker("check", root / "check", readable=(geometry_root,)))
            for state in (("nominal",) if condition == "RULE" else ("nominal", "variation")):
                condition = conditions[0] if state == "nominal" else "ABC"
                began = perf_counter_ns()
                did = deformation_id if condition == "ABC" else None
                facts = requirements["states"][state] if requirements else {}
                endpoint = candidate["endpoints"][state]
                build_dir = root / "build" / state
                task = {"family_id": item["family_id"], "endpoint": endpoint,
                        "requirement_ids": list(facts), "rules_only": condition == "RULE"}
                phase = "build"
                build = _run_worker("build", task, build_dir, began if force_timeout else deadline,
                                    journal, item, condition, did, builder)
                if build["status"] == "rejected":
                    if condition != "RULE":
                        phase = "rules"
                        raise ValueError("Unexpected rule rejection: " + ", ".join(build["codes"]))
                    row = publish("rules", "rules.json", encode({"codes": build["codes"]}))
                    terminal(condition, "rejected", began, "pre_cad_rule_rejection", [row])
                    return
                step_raw = (build_dir / build["step"]).read_bytes()
                if build["step_sha256"] != digest(step_raw):
                    raise ValueError("Worker STEP changed after construction")
                stem = f"{state}.step"
                native_raw = (build_dir / "native.brep").read_bytes()
                if state == "nominal":
                    a_data = {key: build[key] for key in ("graph_sha256", "step_sha256", "repeatability", "roundtrip")}
                    a_row = publish("construction", "construction.json", encode(a_data))
                    step_row = publish("step", stem, step_raw)
                    terminal("A", "pass", began, outputs=(a_row, step_row))
                    condition = "AB"
                    began = perf_counter_ns()
                phase = "measurement"
                check_dir = root / "check" / state
                geometry = geometry_root / state
                geometry.mkdir()
                write(geometry / "geometry.step", step_raw)
                write(geometry / "native.brep", native_raw)
                reference = requirements["reference_by_state"].get(state)
                if reference:
                    write(geometry / "reference.step", refs[reference])
                check = {"family_id": item["family_id"], "facts": facts, "config": conf,
                         "catalog": build["catalog"], "step": str(geometry / "geometry.step"),
                         "native": str(geometry / "native.brep"),
                         "reference": str(geometry / "reference.step") if reference else None}

                measured = _run_worker("check", check, check_dir, deadline, journal, item,
                                       condition, did, checker)
                states[state] = measured
                for rid, result in measured["step"]["requirements"].items():
                    journal.event(item, condition, "measurement", result["status"], reason=result["reason"],
                                  requirement_id=rid, bindings=build["bindings"][rid], deformation_id=did)
                report = {"state": state, "measured": measured, "bindings": build["bindings"],
                          "graph_sha256": build["graph_sha256"], "step_sha256": build["step_sha256"],
                          "reference_sha256": digest(refs[reference]) if reference else None}
                if state == "nominal":
                    row = publish("measurement", "nominal.json", encode(report))
                    terminal("AB", _check_status(measured["step"], geometry_only=True), began, outputs=(row,))
                else:
                    phase = "deformation"
                    report["deformation"] = {
                        view: compare_deformation(states["nominal"][view], measured[view], deformation)
                        for view in ("native", "step")}
                    results = report["deformation"]["step"]["requirements"]
                    row = publish("deformation", "variation.json", encode(report))
                    step_row = publish("step", stem, step_raw)
                    status = _aggregate([_check_status(states["nominal"]["step"]),
                                         _check_status(measured["step"]),
                                         *(value["status"] for value in results.values())])
                    terminal("ABC", status, began, outputs=(row, step_row))
    except Exception as exc:
        status = "timeout" if isinstance(exc, subprocess.TimeoutExpired) else "fail"
        if status == "timeout":
            exc = WorkerFailure({"stage": phase, "error_type": "TimeoutExpired",
                                 "message": f"Worker exceeded the sample deadline ({item['timeout_seconds']} s)"})
        for remaining in conditions:
            if remaining in terminated:
                continue
            path = f"samples/{sample}/{remaining.lower()}-failure.json"
            if remaining == condition:
                why = exc
                state = status
            else:
                why = RuntimeError(f"Upstream {condition} did not complete")
                state = "blocked"
            row = failure(out, path, state, getattr(why, "stage", phase), why)
            publications.append(row)
            terminal(remaining, state, began if remaining == condition else perf_counter_ns(),
                     str(why), (row,))


def _lock(out, journal, environment, manifest_raw, publications, mode):
    write(out / "environment.json", environment)
    publications.extend([
        artifact("environment", "environment.json", environment),
        artifact("events", journal.path.name, journal.path.read_bytes()),
    ])
    lock = {"version": "phase4.observations.v1", "run_id": journal.run_id, "mode": mode,
            "manifest_sha256": digest(manifest_raw), "artifacts": publications}
    write(out / "observation-lock.json", encode(lock))


def run(manifest, out, *, selected=None, timeout_sample=None, worker=launch):
    out = output_directory(out)
    assets = ledger()
    validation = validators(assets)
    environment = encode(environment_record())
    journal = Journal(out, validation["event"], digest(environment))
    publications = []
    try:
        _, plan, inputs, candidates, requirements, config, references = load(manifest)
        ids = set(candidates)
        if selected is not None and (not selected or not selected <= ids or selected == ids):
            raise ValueError("A smoke selection must be a nonempty proper subset of the frozen candidates")
        if timeout_sample is not None and (selected is None or timeout_sample not in selected):
            raise ValueError("Timeout injection requires a selected smoke sample")
    except Exception as exc:
        # A malformed manifest cannot provide IDs. Use the signed plan for the
        # rejected invocation's logical slots and bind the same failure to each.
        manifest_raw = frozen_file(MANIFEST, assets)
        plan = decode(manifest_raw)
        row = failure(out, "failure.json", "fail", "input_validation", exc)
        for item in plan["items"]:
            for condition in item["conditions"]:
                journal.event(item, condition, "plan", "planned")
        for item in plan["items"]:
            for condition in item["conditions"]:
                journal.event(item, condition, "terminal", "fail", reason=str(exc) or type(exc).__name__,
                              outputs=(row,))
        _lock(out, journal, environment, manifest_raw, [row], "input_rejected")
        return 1

    journal.inputs = [artifact("public_input", f"{DATA}/{name}", raw) for name, raw in sorted(inputs.items())]
    for item in plan["items"]:
        for condition in item["conditions"]:
            journal.event(item, condition, "plan", "planned")
    for item in plan["items"]:
        sample = item["sample_id"]
        if selected is not None and sample not in selected:
            for condition in item["conditions"]:
                journal.event(item, condition, "terminal", "not_run", reason="outside_smoke_selection")
            continue
        _sample(out, item, candidates[sample], requirements.get(sample), config, references,
                journal, publications, worker, sample == timeout_sample)
    _lock(out, journal, environment, inputs[MANIFEST], publications, "smoke" if selected is not None else "formal")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sample", action="append", help="Select a proper subset for a controlled smoke run")
    parser.add_argument("--inject-timeout", help="Expire one selected smoke sample at the parent deadline")
    args = parser.parse_args(argv)
    try:
        return run(args.manifest, args.out, selected=set(args.sample) if args.sample else None,
                   timeout_sample=args.inject_timeout)
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
