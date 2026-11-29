"""Run the frozen RET-001 verifier with its report redirected to stage 2."""

import importlib.util
from pathlib import Path
import sys
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "agent-work/data/RET-001-retrieval-manifest"
OUTPUT = ROOT / "work/stage2/ret001-verification-report.json"


def main():
    location = importlib.util.spec_from_file_location("ret001_verifier", SOURCE / "generator/verify_manifest.py")
    verifier = importlib.util.module_from_spec(location)
    sys.modules[location.name] = verifier
    location.loader.exec_module(verifier)
    original_write = Path.write_text

    def write_report(path, *args, **kwargs):
        if path != SOURCE / "verification-report.json":
            raise RuntimeError(f"Unexpected write from RET-001 verifier: {path.name}")
        return original_write(OUTPUT, *args, **kwargs)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with patch.object(Path, "write_text", write_report):
        return verifier.main()


if __name__ == "__main__":
    raise SystemExit(main())
