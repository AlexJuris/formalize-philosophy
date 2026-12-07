#!/usr/bin/env python3
"""Generate or verify every checked example through the published checker CLI."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = Path(__file__).resolve().parent
CHECKER = ROOT / "formalize-philosophy" / "scripts" / "check_argument.py"
CASES = (
    ("01-socrates", "VALID", None, None),
    ("02-cogito", "VALID", "TAUTOLOGICAL_CONCLUSION", True),
    ("03-hesperus-phosphorus", "VALID", None, None),
    ("04-kripke-necessity", "UNRESOLVED", "ROUTE_REQUIRED", None),
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Regenerate in a temporary directory and compare with committed reports.",
    )
    args = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix=".example-check-", dir=EXAMPLES) as temp_dir:
        for directory, expected, expected_code, tautology in CASES:
            case = EXAMPLES / directory
            if args.check:
                output = Path(temp_dir) / directory / "machine_check.json"
            else:
                output = case / "machine_check.json"
            output.parent.mkdir(parents=True, exist_ok=True)
            completed = subprocess.run(
                [
                    sys.executable,
                    str(CHECKER),
                    "--source",
                    str(case / "source.txt"),
                    "--argument",
                    str(case / "formalization.json"),
                    "--output",
                    str(output),
                ],
                cwd=ROOT,
                check=False,
            )
            expected_exit = 0 if expected in {"VALID", "INVALID", "UNKNOWN"} else 2
            if completed.returncode != expected_exit:
                raise RuntimeError(
                    f"{directory}: checker exit {completed.returncode}; expected {expected_exit}"
                )
            report = json.loads(output.read_text(encoding="utf-8"))
            if report["status"] != expected:
                raise AssertionError(f"{directory}: {report['status']} != {expected}")
            if expected_code is not None:
                codes = {item["code"] for item in report["diagnostics"]}
                if expected_code not in codes:
                    raise AssertionError(f"{directory}: missing diagnostic {expected_code}")
            if tautology is not None and report["conclusion_tautology"] is not tautology:
                raise AssertionError(f"{directory}: unexpected conclusion_tautology")
            if expected == "UNRESOLVED":
                routes = {
                    item.get("route_to")
                    for item in report["diagnostics"]
                    if "route_to" in item
                }
                if "modal" not in routes:
                    raise AssertionError(f"{directory}: missing modal route")
            if args.check:
                committed = json.loads((case / "machine_check.json").read_text(encoding="utf-8"))
                if committed != report:
                    raise AssertionError(f"{directory}: committed report is stale")
            print(f"{directory}: {report['status']}" + (" (verified)" if args.check else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
