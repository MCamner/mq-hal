"""Transport for mq-agent's routing-outcome transfer status.

mq-agent owns the comparison: it runs mqobsidian's write gate in check mode
against its runtime store and reports a state, the counts and the last transfer
record. This module only carries that report across the process boundary.

The boundary invariant:

    Transport may establish whether a status report was obtained; it may not
    establish anything about the stores when no report was obtained.

`mq-agent route outcomes status --json` exits 0 whatever the state: the state
is in the report, not in the exit code. So any non-zero exit means no report
was obtained, whatever stdout contains. mq-hal never reads either store.
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from typing import Any

from hal.stack import find_mq_agent


TRANSFER_STATUS_COMMAND = ["mq-agent", "route", "outcomes", "status", "--json"]

# The contract mq-hal declares under compatibility.consumes. Checking it confirms
# the parcel is the one that was ordered; it is not a check of the contents.
TRANSFER_STATUS_SCHEMA = "mq.route-outcome-transfer-status.v1"


@dataclass(frozen=True)
class TransferStatusResult:
    data: dict[str, Any] | None
    raw: str
    command: list[str]
    returncode: int
    error: str

    @property
    def ok(self) -> bool:
        return self.data is not None


def read_transfer_status(timeout: int = 60) -> TransferStatusResult:
    """Run mq-agent's outcome transfer status command and return the report, or nothing.

    A result with `data is None` says only that no report was obtained, never
    anything about the stores.
    """
    mq_agent = find_mq_agent()
    if not mq_agent:
        return TransferStatusResult(
            data=None, raw="", command=TRANSFER_STATUS_COMMAND, returncode=127,
            error="mq-agent not found",
        )

    command = [mq_agent, *TRANSFER_STATUS_COMMAND[1:]]
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired:
        return TransferStatusResult(
            data=None, raw="", command=command, returncode=124,
            error="mq-agent route outcomes status timed out",
        )
    except OSError as exc:
        return TransferStatusResult(
            data=None, raw="", command=command, returncode=1, error=str(exc),
        )

    raw = (result.stdout or "").strip()
    returncode = int(result.returncode)
    if returncode != 0:
        return TransferStatusResult(
            data=None, raw=raw, command=command, returncode=returncode,
            error=(result.stderr or "").strip() or "mq-agent route outcomes status failed",
        )

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        return TransferStatusResult(
            data=None, raw=raw, command=command, returncode=1,
            error=f"could not parse mq-agent transfer status JSON: {exc}",
        )

    if not isinstance(parsed, dict):
        return TransferStatusResult(
            data=None, raw=raw, command=command, returncode=1,
            error="mq-agent transfer status JSON was not an object",
        )

    schema = parsed.get("schema")
    if schema != TRANSFER_STATUS_SCHEMA:
        return TransferStatusResult(
            data=None, raw=raw, command=command, returncode=1,
            error=f"expected {TRANSFER_STATUS_SCHEMA}, got {schema!r} — this is not a transfer status",
        )

    return TransferStatusResult(data=parsed, raw=raw, command=command, returncode=0, error="")
