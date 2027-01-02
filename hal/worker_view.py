"""Present producer states verbatim; no local worker authority or thresholds."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hal.worker import read_worker_status  # noqa: E402


def show(value) -> str:
    text = '—' if value is None else str(value)
    return ''.join(ch if ch.isprintable() else repr(ch)[1:-1] for ch in text)


def render(report: dict) -> None:
    print('MQ Agent workers')
    if not report.get('available'):
        print('  ' + show(report.get('error')))
        return
    if not report['tasks']:
        print('  no worker records')
    for task in report['tasks']:
        print(f"  {show(task.get('task_id'))}  {show(task.get('agent'))}  {show(task.get('state'))}")
        print(f"    reason {show(task.get('reason'))}  verification {show(task.get('verification_status'))}")
        print(f"    heartbeat {show(task.get('heartbeat_at'))}  lease_current {show(task.get('lease_current'))}")
        print(f"    deadline {show(task.get('deadline'))}  next {show(task.get('next_action'))}")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog='mq-hal worker', description='Read mq-agent worker status')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    result = read_worker_status()
    if not result.ok:
        print(result.error, file=sys.stderr)
        return result.returncode or 1
    if args.json:
        sys.stdout.write(result.raw)
    else:
        render(result.data or {})
    return result.returncode


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
