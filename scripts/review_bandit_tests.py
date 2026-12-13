"""Match every test-only Bandit finding to an explicitly reviewed code fragment."""

import argparse
import collections
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "config/bandit-tests-reviewed.json"


def fingerprint(finding):
    # Ignore line-number shifts, but require the same rule, file and source text.
    code = "\n".join(
        line.split(" ", 1)[1].strip() for line in finding["code"].splitlines()
    )
    key = [finding["filename"], finding["test_id"], code]
    return hashlib.sha256(json.dumps(key).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--record-reviewed", action="store_true")
    args = parser.parse_args()
    result = subprocess.run(
        [sys.executable, "-m", "bandit", "-r", "tests", "-f", "json"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    print(result.stderr, end="")
    print(result.stdout, end="")
    print(f"Raw Bandit tests exit code: {result.returncode}")
    if result.returncode not in (0, 1):
        return result.returncode
    report = json.loads(result.stdout)
    if report["errors"]:
        print("Bandit could not analyze all test files")
        return 2
    reasons = {
        "B101": "Pytest assertion; tests are run without Python -O.",
        "B105": "Synthetic credentials in isolated test cases; no real secret.",
        "B404": "Fixture imports subprocess to start the supplied Java server.",
        "B603": "Fixture uses resolved Java executable and a constant argv, shell=False.",
    }
    findings = report["results"]
    if args.record_reviewed:
        if any(f["test_id"] not in reasons for f in findings):
            raise ValueError("An unreviewed finding requires investigation")
        entries = [
            {
                "fingerprint": fingerprint(f),
                "file": f["filename"],
                "rule": f["test_id"],
                "code": f["code"],
                "reason": reasons[f["test_id"]],
            }
            for f in findings
        ]
        BASELINE.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n")
        print(f"Recorded {len(entries)} explicitly reviewed test findings")
        return 0
    expected = collections.Counter(
        entry["fingerprint"] for entry in json.loads(BASELINE.read_text())
    )
    actual = collections.Counter(fingerprint(f) for f in findings)
    unexpected = actual - expected
    if unexpected:
        print(f"FAIL: {sum(unexpected.values())} unreviewed Bandit test findings")
        return 1
    print(f"PASS: {len(findings)} test findings match reviewed source fragments")
    return 0


if __name__ == "__main__":
    sys.exit(main())
