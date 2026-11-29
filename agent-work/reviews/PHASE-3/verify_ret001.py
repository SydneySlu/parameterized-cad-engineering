"""Run the frozen RET-001 verifier without modifying its phase-2 report."""

import argparse
import importlib.util
from pathlib import Path
import sys
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "agent-work/data/RET-001-retrieval-manifest"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tracked-only", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("work/stage3/ret001-verification-report.json"))
    args = parser.parse_args()
    output = args.out if args.out.is_absolute() else ROOT / args.out
    output.parent.mkdir(parents=True, exist_ok=True)

    location = importlib.util.spec_from_file_location("ret001_verifier_phase3", SOURCE / "generator/verify_manifest.py")
    verifier = importlib.util.module_from_spec(location)
    sys.modules[location.name] = verifier
    location.loader.exec_module(verifier)
    original_write = Path.write_text

    def redirect_report(path, *write_args, **kwargs):
        if path != SOURCE / "verification-report.json":
            raise RuntimeError(f"Unexpected RET-001 verifier write: {path}")
        return original_write(output, *write_args, **kwargs)

    argv = ["verify_manifest.py"] + (["--tracked-only"] if args.tracked_only else [])
    with patch.object(Path, "write_text", redirect_report), patch.object(sys, "argv", argv):
        return verifier.main()


if __name__ == "__main__":
    raise SystemExit(main())
