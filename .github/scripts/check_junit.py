"""Fail closed on missing or incomplete reports from the public test job."""

import json
import os
from pathlib import Path
from xml.etree import ElementTree as ET

MIN_TESTS = 71


def check():
    summary = [f"Commit {os.getenv('GITHUB_SHA', 'local')}"]
    errors = []
    try:
        root = ET.parse("fast.xml").getroot()
        cases = list(root.iter("testcase"))
        summary.append(f"Collected {len(cases)} tests, minimum {MIN_TESTS}")
        if len(cases) < MIN_TESTS:
            errors.append("Too few tests")
        suites = list(root.iter("testsuite"))
        if not suites or sum(int(s.get("tests", "0")) for s in suites) != len(cases):
            errors.append("Inconsistent JUnit counts")
        for tag, attr in (("failure", "failures"), ("error", "errors"), ("skipped", "skipped")):
            count = sum(1 for _ in root.iter(tag))
            summary.append(f"{attr} {count}")
            if count or any(int(s.get(attr, "0")) for s in [root, *suites]):
                errors.append(f"Unexpected {attr}")
    except (OSError, ET.ParseError, ValueError):
        errors.append("Missing or invalid fast.xml")

    try:
        rows = json.loads(Path("outputs/whitebox/results.json").read_bytes())
        passed = sum(r["passed"] is True for r in rows)
        summary.append(f"White-box {passed}/{len(rows)}")
        if passed != len(rows) or passed < 96:
            errors.append("Incomplete white-box checks")
        report = json.loads(Path("outputs/compression/benchmark.json").read_bytes())
        summary.append(f"Verified planes {report['verified']}, rejected inputs {report['rejected']}")
        if (report["verified"] != 30 or report["rejected"] != 12
                or len(report["rows"]) != 10 or not all(r["exact"] for r in report["rows"])):
            errors.append("Incomplete codec checks")
    except (OSError, ValueError, TypeError, KeyError):
        errors.append("Missing or invalid verification reports")

    Path("summary.txt").write_text("\n".join(summary + errors) + "\n", encoding="utf8")
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    check()
