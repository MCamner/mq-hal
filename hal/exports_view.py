"""Human presentation of mq-agent's canonical export status.

mq-agent owns the verdict (`consumer_ready`) and its reason; mqobsidian owns
the refresh record. This module shows what they reported.

The boundary invariant:

    Presentation may expose the report and its conclusions; it must not
    derive a new conclusion, threshold, or remedy of its own.

So there is no age threshold here and no state mapping: ages print as given,
the refresh state prints verbatim, and a future state or field is not
interpreted. The exit code is mq-agent's own.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from hal.exports import read_export_status  # noqa: E402


_RESET = "\033[0m"
_GREEN = "\033[32m"
_RED = "\033[31m"
_WIDTH = 20


def _colour_enabled() -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    return sys.stdout.isatty()


def _verdict(ready: Any) -> str:
    text = "yes" if ready is True else "no" if ready is False else str(ready)
    if not _colour_enabled() or not isinstance(ready, bool):
        return text
    return f"{_GREEN if ready else _RED}{text}{_RESET}"


def _show(value: Any) -> str:
    return "—" if value is None else str(value)


def render(report: dict[str, Any]) -> None:
    """Show the report. Conclude nothing from it."""
    print("MQ Obsidian Exports")
    print(f"  {'consumer ready':<{_WIDTH}} {_verdict(report.get('consumer_ready'))}")
    if report.get("reason"):
        print(f"  {'reason':<{_WIDTH}} {report['reason']}")
    print(f"  {'max age (s)':<{_WIDTH}} {_show(report.get('max_manifest_age_seconds'))}")
    print(f"  {'checked at':<{_WIDTH}} {_show(report.get('checked_at'))}")

    surfaces = report.get("surfaces")
    if isinstance(surfaces, list) and surfaces:
        print()
        print("Surfaces (age in seconds)")
        for surface in surfaces:
            if not isinstance(surface, dict):
                continue
            print(f"  {_show(surface.get('key')):<{_WIDTH}} {_show(surface.get('age_seconds')):>10}"
                  f"  {_show(surface.get('generated_at'))}")

    refresh = report.get("last_refresh")
    if isinstance(refresh, dict):
        print()
        print(f"Last refresh: {_show(refresh.get('state'))}")
        if refresh.get("error"):
            print(f"  {'error':<{_WIDTH}} {refresh['error']}")
        record = refresh.get("record")
        if isinstance(record, dict):
            print(f"  {'attempted at':<{_WIDTH}} {_show(record.get('attempted_at'))}")
            print(f"  {'ok':<{_WIDTH}} {_show(record.get('ok'))}")
            print(f"  {'bundle generated':<{_WIDTH}} {_show(record.get('bundle_generated_at'))}")
            for problem in record.get("problems") or []:
                print(f"    - {problem}")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="mq-hal exports",
        description="Show mqobsidian export readiness as reported by mq-agent.",
    )
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args(argv)

    result = read_export_status()
    if not result.ok:
        # No report was obtained. Say only that, on stderr.
        print(result.error, file=sys.stderr)
        return result.returncode or 1

    if args.json:
        print(result.raw)  # the producer's own bytes, never re-serialized
    else:
        render(result.data or {})
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
