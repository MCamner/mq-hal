"""Transport for mq-agent's follow-up status.

mq-agent owns durable task follow-up: the tasks, their states, the stop
reasons, the scheduler verdict, the findings and the reports. This module only
carries `mq-agent follow-up status --json` across the process boundary.

The boundary invariant:

    Transport may establish whether a status report was obtained; it may not
    establish anything about follow-up tasks when no report was obtained.

`mq-agent follow-up status --json` exits 0 whether or not something is wrong:
the verdict is in the report (`overall`, `findings`), not in the exit code. So
any non-zero exit means no report was obtained, whatever stdout contains.
mq-hal never opens mq-agent's follow-up store and never changes a task.
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from typing import Any

from hal.stack import find_mq_agent


FOLLOW_UP_STATUS_COMMAND = ["mq-agent", "follow-up", "status", "--json"]

# The contract mq-hal declares under compatibility.consumes. Checking it confirms
# the parcel is the one that was ordered; it is not a check of the contents.
FOLLOW_UP_STATUS_SCHEMA = "mq.follow-up-status.v1"


@dataclass(frozen=True)
class FollowUpStatusResult:
    data: dict[str, Any] | None
    raw: str
    command: list[str]
    returncode: int
    error: str

    @property
    def ok(self) -> bool:
        return self.data is not None


def read_follow_up_status(timeout: int = 60) -> FollowUpStatusResult:
    """Run mq-agent's follow-up status command and return the report, or nothing.

    A result with `data is None` says only that no report was obtained, never
    anything about follow-up tasks.
    """
    mq_agent = find_mq_agent()
    if not mq_agent:
        return FollowUpStatusResult(
            data=None, raw="", command=FOLLOW_UP_STATUS_COMMAND, returncode=127,
            error="mq-agent not found",
        )

    command = [mq_agent, *FOLLOW_UP_STATUS_COMMAND[1:]]
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired:
        return FollowUpStatusResult(
            data=None, raw="", command=command, returncode=124,
            error="mq-agent follow-up status timed out",
        )
    except OSError as exc:
        return FollowUpStatusResult(
            data=None, raw="", command=command, returncode=1, error=str(exc),
        )

    raw = (result.stdout or "").strip()
    returncode = int(result.returncode)
    if returncode != 0:
        return FollowUpStatusResult(
            data=None, raw=raw, command=command, returncode=returncode,
            error=(result.stderr or "").strip() or "mq-agent follow-up status failed",
        )

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        return FollowUpStatusResult(
            data=None, raw=raw, command=command, returncode=1,
            error=f"could not parse mq-agent follow-up status JSON: {exc}",
        )

    if not isinstance(parsed, dict):
        return FollowUpStatusResult(
            data=None, raw=raw, command=command, returncode=1,
            error="mq-agent follow-up status JSON was not an object",
        )

    schema = parsed.get("schema")
    if schema != FOLLOW_UP_STATUS_SCHEMA:
        return FollowUpStatusResult(
            data=None, raw=raw, command=command, returncode=1,
            error=f"expected {FOLLOW_UP_STATUS_SCHEMA}, got {schema!r} — this is not a follow-up status",
        )

    return FollowUpStatusResult(data=parsed, raw=raw, command=command, returncode=0, error="")
