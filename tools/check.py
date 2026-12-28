"""check.py: the repo's one-command check (the pre-commit hook runs it): every test in tests/, plus lint when text exists.

    python -X utf8 tools/check.py

Exit 0 only when everything passes."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(label, cmd):
    r = subprocess.run(cmd, cwd=ROOT, stdin=subprocess.DEVNULL)
    print(f"{'ok  ' if r.returncode == 0 else 'FAIL'} {label}", flush=True)
    return r.returncode == 0


def main():
    py = [sys.executable, "-X", "utf8"]
    ok = True
    if any((ROOT / "tests").glob("test_*.py")):
        ok &= run("tests", py + ["-m", "unittest", "discover", "-s", "tests", "-q"])
    ok &= run("text lint", py + ["tools/batches.py", "lint"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
