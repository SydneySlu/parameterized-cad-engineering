"""Report individual measured values and evaluate the frozen obligations."""

from . import collar, surfaces, tailpiece


def difference(actual, expected, unit):
    delta = actual - expected
    return (delta + 180) % 360 - 180 if unit == "deg" else delta


def values(raw):
    if raw is None or raw == []:
        return []
    return raw if isinstance(raw, list) else [raw]


def compare(raw, fact):
    samples = values(raw)
    if not samples or any(value is None for value in samples):
        return "unverifiable"
    expected = fact["expected"]
    if isinstance(expected, bool):
        passed = all(value is expected for value in samples)
    else:
        passed = all(abs(difference(value, expected, fact["unit"])) <= fact["tolerance"]
                     for value in samples)
    return "pass" if passed else "fail"


def inspect(family, shape, facts, configuration, *, reference=None, catalog=None):
    if family == "speaker_pole_mount_socket":
        measured, details = surfaces.socket(shape, reference, facts, configuration)
    elif family == "stop_bar_tailpiece":
        measured, details = tailpiece.measure(shape, reference, facts, configuration)
    else:
        method = {"set_screw_shaft_collar": collar.measure, "slotted_din_rail_th35_7_5": surfaces.rail,
                  "clevis_fork_head": surfaces.clevis}[family]
        measured, details = method(shape, configuration)
    results = {}
    for key, fact in facts.items():
        raw = (catalog or {}).get(key) if fact["domain"] == "catalog" else measured.get(key)
        reason = details.get("unverifiable", {}).get(key)
        status = "unverifiable" if reason else compare(raw, fact)
        if key == "clevis.pin_hole_axis_height" and details["through"] is False:
            status, reason = "fail", details["through_reason"]
        results[key] = {
            "actual": raw, "status": status, "requirement_id": key, "check": fact["check"],
            "expected": fact["expected"], "unit": fact["unit"], "domain": fact["domain"],
            "tolerance": fact["tolerance"], "frame": f"{family}:frozen_brep_axes",
            "method_version": configuration["method_version"],
            "reason": reason or {"pass": "within_tolerance", "fail": f"{fact['domain']}_obligation_failed",
                       "unverifiable": "missing_or_ambiguous_measurement"}[status],
        }
    return {"requirements": results, "geometry": details}


def compare_deformation(nominal, variation, plan):
    before, after = nominal["requirements"], variation["requirements"]
    results = {}
    for key in [plan["primary"], *plan["linked"], *plan["held"], *plan["introduced"], *plan["retired"]]:
        lhs, rhs = before.get(key), after.get(key)
        delta = []
        expected = plan["expect_delta"].get(key)
        if key in plan["introduced"]:
            status = rhs["status"]
        elif key in plan["retired"]:
            status = "unverifiable"  # No retired geometry is registered in v1.
        elif lhs is None or rhs is None or lhs["status"] == "unverifiable" or rhs["status"] == "unverifiable":
            status = "unverifiable"
        elif isinstance(rhs["expected"], bool):
            status = aggregate([lhs["status"], rhs["status"]])
        else:
            left, right = values(lhs["actual"]), values(rhs["actual"])
            tol = max(lhs["tolerance"], rhs["tolerance"])
            if len(left) != len(right):
                # A catalog count change can add/drop identical slot obligations.
                # Each measured slot must still meet its per-endpoint held value.
                if key.startswith("rail.") and key in plan["held"]:
                    delta = [difference(b, a, rhs["unit"]) for a in left for b in right]
                else:
                    results[key] = {"status": "unverifiable", "expected_delta": expected,
                                    "actual_delta": delta}
                    continue
            else:
                delta = [difference(b, a, rhs["unit"]) for a, b in zip(left, right)]
            if expected is None:
                change_ok = all(abs(value) <= tol for value in delta)
            else:
                change_ok = abs(expected) > tol and all(
                    abs(value) > tol and value * expected > 0 and abs(value - expected) <= tol
                    for value in delta)
            status = aggregate([lhs["status"], rhs["status"], "pass" if change_ok else "fail"])
        results[key] = {"status": status, "expected_delta": expected, "actual_delta": delta}
    return {"id": plan["id"], "primary": plan["primary"], "requirements": results}


def aggregate(statuses):
    if "fail" in statuses:
        return "fail"
    if "unverifiable" in statuses:
        return "unverifiable"
    return "pass"
