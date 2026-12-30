"""Publish a compact summary of the Pytest JUnit report."""
import argparse
import os
from pathlib import Path
import xml.etree.ElementTree as ET


def render_summary(report: Path) -> str:
    root = ET.parse(report).getroot()
    cases = list(root.iter("testcase"))
    counts = {"Passed": 0, "Failed": 0, "Errors": 0, "Skipped": 0}
    for case in cases:
        if case.find("error") is not None:
            counts["Errors"] += 1
        elif case.find("failure") is not None:
            counts["Failed"] += 1
        elif case.find("skipped") is not None:
            counts["Skipped"] += 1
        else:
            counts["Passed"] += 1

    rows = ["## API test results", "", "| Result | Count |", "| --- | ---: |"]
    rows.append(f"| Total reported cases | {len(cases)} |")
    rows.extend(f"| {status} | {count} |" for status, count in counts.items())
    rows.extend(["", "Source: Pytest JUnit XML. See the workflow artifact for details.", ""])
    return "\n".join(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    markdown = render_summary(args.report)
    print(markdown)
    if summary_path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(summary_path).open("a", encoding="utf-8") as stream:
            stream.write(markdown + "\n")


if __name__ == "__main__":
    main()
