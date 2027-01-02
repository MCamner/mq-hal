"""Read mq-agent's worker report. Never open its store or change a task."""
from __future__ import annotations

from dataclasses import dataclass
import json
import subprocess
from typing import Any

from hal.stack import find_mq_agent

SCHEMA = 'mq.agent-worker-status.v1'
COMMAND = ['mq-agent', 'queue', 'worker', 'status', '--json']


@dataclass(frozen=True)
class WorkerStatusResult:
    data: dict[str, Any] | None
    raw: str
    returncode: int
    error: str

    @property
    def ok(self) -> bool:
        return self.data is not None


def read_worker_status(timeout: int = 60) -> WorkerStatusResult:
    binary = find_mq_agent()
    if not binary:
        return WorkerStatusResult(None, '', 127, 'mq-agent not found')
    try:
        result = subprocess.run([binary, *COMMAND[1:]], capture_output=True, text=True,
                                timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return WorkerStatusResult(None, '', 124, 'mq-agent worker status timed out')
    except OSError:
        return WorkerStatusResult(None, '', 1, 'mq-agent worker status unavailable')
    if result.returncode:
        return WorkerStatusResult(None, '', result.returncode, 'mq-agent worker status failed')
    raw = result.stdout or ''
    try:
        data = json.loads(raw)
        if (not isinstance(data, dict) or data.get('schema') != SCHEMA
                or type(data.get('available')) is not bool or not isinstance(data.get('tasks'), list)
                or not all(isinstance(task, dict) for task in data['tasks'])):
            raise ValueError('Invalid worker status contract')
    except ValueError:
        return WorkerStatusResult(None, raw, 1, 'unreadable mq-agent worker status')
    return WorkerStatusResult(data, raw, 0, '')
