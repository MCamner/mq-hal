"""Human presentation of mq-agent's follow-up status.

mq-agent owns the verdicts: each task's state and stop reason, the scheduler
state, `overall`, the findings and their severities, and the reports. This
module shows what mq-agent reported: waiting tasks, the last observation,
what is blocking, and the latest report id.

The boundary invariant:

    Presentation may expose the report and its conclusions; it must not
    derive a new conclusion, threshold, or remedy of its own.

So there is no state-to-health mapping and no staleness rule here. States,
reasons, outcomes, finding codes and severities print verbatim, and a future
value is not interpreted. Colour keys on the supplied `overall` and severity
only. When a report was obtained the exit code is mq-agent's own; when none
was, it is mq-agent's non-zero code or the transport's own (124 timeout, 127
not found, 1 unreadable output). Changing a task is done through
`mq-agent follow-up`, never through mq-hal.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from hal.follow_up import read_follow_up_status  # noqa: E402


# Keyed on the producer's own words; anything else prints uncoloured.
STYLE: dict[str, str] = {
    "ok": "\033[32m",
    "info": "\033[2m",
    "degraded": "\033[33m",
    "warning": "\033[33m",
    "broken": "\033[31m",
}

_RESET = "\033[0m"
_WIDTH = 14


def _colour_enabled() -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    return sys.stdout.isatty()


def _styled(value: Any) -> str:
    text = _show(value)
    style = STYLE.get(text, "")
    if not style or not _colour_enabled():
        return text
    return f"{style}{text}{_RESET}"


def _show(value: Any) -> str:
    """Producer text, with control characters made visible, never executed."""
    if value is None:
        return "—"
    text = str(value)
    if text.isprintable():
        return text
    return "".join(ch if ch.isprintable() else repr(ch)[1:-1] for ch in text)


def _pairs(value: Any) -> str:
    if not isinstance(value, dict):
        return ""
    return "  ".join(f"{_show(key)}={_show(item)}" for key, item in value.items())


def _items(value: Any) -> list[Any]:
    return list(value) if isinstance(value, list) else []


def _row(label: str, value: str) -> None:
    print(f"  {label:<{_WIDTH}} {value}")


def _render_task(task: dict[str, Any]) -> None:
    where = f"{_show(task.get('repo'))}#{_show(task.get('pull_request'))}"
    print(f"  {_show(task.get('task_id'))}  {_show(task.get('state'))}  {where}")
    print(f"    checks {_show(task.get('checks_used'))}/{_show(task.get('max_checks'))}"
          f"  until {_show(task.get('completion'))}  deadline {_show(task.get('deadline'))}")
    print(f"    last observed {_show(task.get('last_observed_at'))}"
          f"  outcome {_show(task.get('last_outcome'))}  reason {_show(task.get('last_reason'))}")
    if task.get("next_check_at"):
        print(f"    next check {_show(task['next_check_at'])}")
    if task.get("report_id"):
        print(f"    report {_show(task['report_id'])}")
    deliveries = _pairs(task.get("deliveries"))
    if deliveries:
        print(f"    delivery {deliveries}")


def render(report: dict[str, Any]) -> None:
    """Show the report. Conclude nothing from it."""
    print(f"MQ Follow-up  {_styled(report.get('overall'))}")

    scheduler = report.get("scheduler") if isinstance(report.get("scheduler"), dict) else {}
    line = _show(scheduler.get("state"))
    if scheduler.get("interval_seconds") is not None:
        line += f", every {_show(scheduler['interval_seconds'])}s"
    if scheduler.get("registered_at"):
        line += f", registered {_show(scheduler['registered_at'])}"
    _row("scheduler", line)

    beat = report.get("heartbeat")
    if isinstance(beat, dict):
        _row("last run", f"{_show(beat.get('started_at'))} → {_show(beat.get('finished_at'))}")
        _row("", f"observations {_show(beat.get('observations'))}"
                 f", deliveries {_show(beat.get('deliveries_attempted'))}"
                 f", problems {_show(beat.get('problems'))}")
    else:
        _row("last run", "—")

    totals = report.get("deliveries") if isinstance(report.get("deliveries"), dict) else {}
    _row("deliveries",
         "  ".join(f"{_show(key)} {_show(value)}" for key, value in totals.items()) or "—")
    notifications = report.get("notifications")
    if isinstance(notifications, dict) and notifications:
        _row("notify", "  ".join(f"{_show(ch)} since {_show(since)}"
                                 for ch, since in notifications.items()))
    _row("generated at", _show(report.get("generated_at")))

    tasks = _items(report.get("tasks"))
    print()
    title = "Tasks"
    if report.get("tasks_truncated") is True:
        title += " (truncated by mq-agent; not every task is listed)"
    print(title)
    counts = _pairs(report.get("task_counts"))
    if counts:
        print(f"  by state: {counts}")
    if not tasks:
        print("  no follow-up tasks")
    for task in tasks:
        if isinstance(task, dict):
            _render_task(task)
        else:
            print(f"  {_show(task)}")

    unavailable = report.get("unavailable")
    if isinstance(unavailable, list) and unavailable:
        print()
        print("Unreadable records")
        for item in unavailable:
            print(f"  - {_show(item)}")

    findings = _items(report.get("findings"))
    if findings:
        print()
        print("Findings")
        for finding in findings:
            if not isinstance(finding, dict):
                print(f"  {_show(finding)}")
                continue
            line = f"  {_styled(finding.get('severity'))}  {_show(finding.get('code'))}"
            if finding.get("task_id"):
                line += f"  [{_show(finding['task_id'])}]"
            if finding.get("count") is not None:
                line += f"  ({_show(finding['count'])})"
            print(line)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="mq-hal follow-up",
        description="Show durable task follow-up status as reported by mq-agent.",
    )
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args(argv)

    result = read_follow_up_status()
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
