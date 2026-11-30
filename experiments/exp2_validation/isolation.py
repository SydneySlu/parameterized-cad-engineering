"""Run a worker with a narrowly scoped macOS Seatbelt profile."""

import json
import os
import sys
from pathlib import Path

from .io import ROOT


def worker_options(writable, readable=()):
    writable = writable.resolve()
    python = Path(sys.executable)
    venv = Path(sys.prefix)
    readable = (
        ROOT / "src", ROOT / "experiments/exp2_validation", venv,
        python.resolve().parents[4], Path(sys.base_prefix).resolve(),
        Path("/opt/homebrew/opt"), Path("/opt/homebrew/Cellar"),
        Path("/System"), Path("/usr/lib"), Path("/usr/share"), Path("/private/var/db/dyld"),
        writable, *readable,
    )
    parents = {parent for path in readable for parent in Path(path).parents}
    profile = ["(version 1)", "(deny default)", "(allow process-exec process-fork sysctl-read)",
               '(allow file-read* (literal "/"))',
               "(allow mach-lookup)", '(allow file-read* (literal "/dev/null") (literal "/dev/urandom"))']
    profile += [f"(allow file-read-metadata (literal {json.dumps(str(path), ensure_ascii=False)}))"
                for path in sorted(parents)]
    # Python enumerates the parent directory to resolve namespace packages.
    profile += [f"(allow file-read-data (literal {json.dumps(str(path), ensure_ascii=False)}))"
                for path in (ROOT, ROOT / "experiments")]
    profile += [f"(allow file-read* (subpath {json.dumps(str(path), ensure_ascii=False)}))" for path in readable]
    profile += [f"(allow file-write* (subpath {json.dumps(str(writable), ensure_ascii=False)}))"]
    environment = {"PATH": "/usr/bin:/bin", "TMPDIR": str(writable), "HOME": str(writable),
                   "PYTHONPATH": os.pathsep.join((str(ROOT / "src"), str(ROOT))),
                   "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "en_US.UTF-8"}
    return ["/usr/bin/sandbox-exec", "-p", "\n".join(profile), str(python), "-B"], {
        "cwd": writable, "env": environment,
    }
