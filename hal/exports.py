"""Transport for mq-agent's canonical export status.

mq-agent owns the readiness verdict: it runs its own consumer against
mqobsidian's export bundle and reports whether it would accept it, why not,
the surface ages and mqobsidian's last refresh record. This module only
carries that report across the process boundary.

The boundary invariant:

    Transport may establish whether a status report was obtained; it may not
    establish anything about export freshness when no report was obtained.

`mq-agent obsidian exports status --json` exits 0 whether or not the bundle is
ready: readiness is in the report, not in the exit code. So any non-zero exit
means no report was obtained, whatever stdout contains. mq-hal never reads the
vault itself.
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from typing import Any

from hal.stack import find_mq_agent


EXPORT_STATUS_COMMAND = ["mq-agent", "obsidian", "exports", "status", "--json"]

# The contract mq-hal declares under compatibility.consumes. Checking it confirms
# the parcel is the one that was ordered; it is not a check of the contents.
EXPORT_STATUS_SCHEMA = "mq.obsidian-export-status.v1"


@dataclass(frozen=True)
class ExportStatusResult:
    data: dict[str, Any] | None
    raw: str
    command: list[str]
    returncode: int
    error: str

    @property
    def ok(self) -> bool:
        return self.data is not None


def read_export_status(timeout: int = 60) -> ExportStatusResult:
    """Run mq-agent's export status command and return the report, or nothing.

    A result with `data is None` says only that no report was obtained, never
    anything about the export bundle.
    """
    mq_agent = find_mq_agent()
    if not mq_agent:
        return ExportStatusResult(
            data=None, raw="", command=EXPORT_STATUS_COMMAND, returncode=127,
            error="mq-agent not found",
        )

    command = [mq_agent, *EXPORT_STATUS_COMMAND[1:]]
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired:
        return ExportStatusResult(
            data=None, raw="", command=command, returncode=124,
            error="mq-agent obsidian exports status timed out",
        )
    except OSError as exc:
        return ExportStatusResult(
            data=None, raw="", command=command, returncode=1, error=str(exc),
        )

    raw = (result.stdout or "").strip()
    returncode = int(result.returncode)
    if returncode != 0:
        return ExportStatusResult(
            data=None, raw=raw, command=command, returncode=returncode,
            error=(result.stderr or "").strip() or "mq-agent obsidian exports status failed",
        )

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        return ExportStatusResult(
            data=None, raw=raw, command=command, returncode=1,
            error=f"could not parse mq-agent export status JSON: {exc}",
        )

    if not isinstance(parsed, dict):
        return ExportStatusResult(
            data=None, raw=raw, command=command, returncode=1,
            error="mq-agent export status JSON was not an object",
        )

    schema = parsed.get("schema")
    if schema != EXPORT_STATUS_SCHEMA:
        return ExportStatusResult(
            data=None, raw=raw, command=command, returncode=1,
            error=f"expected {EXPORT_STATUS_SCHEMA}, got {schema!r} — this is not an export status",
        )

    return ExportStatusResult(data=parsed, raw=raw, command=command, returncode=0, error="")
