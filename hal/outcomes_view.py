"""Human presentation of mq-agent's routing-outcome transfer status.

mq-agent owns the state and its counts; mqobsidian owns the transfer record.
This module shows what they reported.

The boundary invariant:

    Presentation may expose the report and its conclusions; it must not
    derive a new conclusion, threshold, or remedy of its own.

So there is no state mapping and no colour rule keyed on counts: the state
prints verbatim, counts print as given, and a future state or field is not
interpreted. The exit code is mq-agent's own.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from hal.outcomes import read_transfer_status  # noqa: E402


_WIDTH = 20


def _show(value: Any) -> str:
    return "—" if value is None else str(value)


def _counts(counts: Any, indent: str) -> None:
    if isinstance(counts, dict):
        for key, value in counts.items():
            print(f"{indent}{str(key):<{_WIDTH}} {_show(value)}")


def render(report: dict[str, Any]) -> None:
    """Show the report. Conclude nothing from it."""
    print("MQ Routing Outcome Transfer")
    print(f"  {'state':<{_WIDTH}} {_show(report.get('state'))}")
    if report.get("error"):
        print(f"  {'error':<{_WIDTH}} {report['error']}")
    print(f"  {'checked at':<{_WIDTH}} {_show(report.get('checked_at'))}")
    _counts(report.get("counts"), "  ")

    last = report.get("last_transfer")
    if isinstance(last, dict):
        print()
        print(f"Last transfer: {_show(last.get('state'))}")
        if last.get("error"):
            print(f"  {'error':<{_WIDTH}} {last['error']}")
        record = last.get("record")
        if isinstance(record, dict):
            print(f"  {'attempted at':<{_WIDTH}} {_show(record.get('attempted_at'))}")
            print(f"  {'ok':<{_WIDTH}} {_show(record.get('ok'))}")
            if record.get("error"):
                print(f"  {'aborted':<{_WIDTH}} {record['error']}")
            _counts(record.get("counts"), "    ")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="mq-hal outcomes",
        description="Show routing-outcome transfer drift as reported by mq-agent.",
    )
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args(argv)

    result = read_transfer_status()
    if not result.ok:
        print(result.error, file=sys.stderr)
        return result.returncode or 1

    if args.json:
        print(result.raw)  # the producer's own bytes, never re-serialized
    else:
        render(result.data or {})
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
