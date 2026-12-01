#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPYCACHEPREFIX="${TMPDIR:-/tmp}/mq-hal-pycache"

echo "SMOKE: outcomes"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# Sentinel reports: a drift with a failed last transfer, an unavailable check,
# and a future state. mq-hal shows them; it concludes nothing.
cat >"$TMP/drift.json" <<'JSON'
{"schema":"mq.route-outcome-transfer-status.v1","checked_at":"2026-12-01T00:00:00Z","state":"drift","counts":{"examined":164,"added":0,"already_present":163,"rejected":0,"conflicts":0,"source_only":1,"destination_only":0},"error":null,"last_transfer":{"state":"recorded","record":{"schema":"routing-transfer-status.v1","source":"mqobsidian-routing-transfer","attempted_at":"2026-11-30T12:00:00Z","ok":false,"counts":{"examined":5,"added":4,"already_present":0,"rejected":1,"conflicts":0,"source_only":0,"destination_only":0},"error":null},"error":null},"future_extension":{"opaque":true}}
JSON
cat >"$TMP/unavailable.json" <<'JSON'
{"schema":"mq.route-outcome-transfer-status.v1","checked_at":"2026-12-01T00:00:00Z","state":"unavailable","counts":null,"error":"ERROR-SENTINEL source store not found","last_transfer":{"state":"absent","record":null,"error":null}}
JSON
cat >"$TMP/future.json" <<'JSON'
{"schema":"mq.route-outcome-transfer-status.v1","checked_at":"2026-12-01T00:00:00Z","state":"STATE-SENTINEL","counts":{"examined":0,"added":0,"already_present":0,"rejected":0,"conflicts":0,"source_only":0,"destination_only":0},"error":null,"last_transfer":{"state":"LAST-SENTINEL","record":null,"error":"LAST-ERROR-SENTINEL"}}
JSON

_fake() {
  cat >"$TMP/$1" <<FAKE
#!/usr/bin/env bash
set -euo pipefail
if [[ "\$*" != "route outcomes status --json" ]]; then
  echo "unexpected mq-agent args: \$*" >&2
  exit 9
fi
$2
FAKE
  chmod +x "$TMP/$1"
}

_fake drift "cat '$TMP/drift.json'"
_fake unavailable "cat '$TMP/unavailable.json'"
_fake future "cat '$TMP/future.json'"
_fake crash "cat '$TMP/drift.json'; exit 1"
_fake slow "sleep 5"
_fake badjson "printf '%s\n' 'not json{'"
_fake wrongschema "printf '%s\n' '{\"schema\":\"mq.obsidian-export-status.v1\"}'"

echo "[1/10] syntax"
python3 -m py_compile hal/outcomes.py hal/outcomes_view.py

echo "[2/10] mq-agent missing — no report, rc 127"
env -u MQ_AGENT_BIN HOME="$TMP/emptyhome" PATH="/usr/bin:/bin" python3 -c "
from hal.outcomes import read_transfer_status
r = read_transfer_status()
assert r.data is None and r.returncode == 127 and not r.ok, r
"

echo "[3/10] timeout — no report, rc 124"
MQ_AGENT_BIN="$TMP/slow" python3 -c "
from hal.outcomes import read_transfer_status
r = read_transfer_status(timeout=1)
assert r.data is None and r.returncode == 124, r
"

echo "[4/10] drift and unavailable are reports, carried unchanged"
MQ_AGENT_BIN="$TMP/drift" python3 -c "
from hal.outcomes import read_transfer_status
r = read_transfer_status()
assert r.ok and r.returncode == 0 and r.data['state'] == 'drift', r
assert r.data['future_extension'] == {'opaque': True}, r.data
"
MQ_AGENT_BIN="$TMP/unavailable" python3 -c "
from hal.outcomes import read_transfer_status
r = read_transfer_status()
assert r.ok and r.data['state'] == 'unavailable', r
"

echo "[5/10] non-zero exit is not a report, even with stdout"
MQ_AGENT_BIN="$TMP/crash" python3 -c "
from hal.outcomes import read_transfer_status
r = read_transfer_status()
assert r.data is None and r.returncode == 1, r
"

echo "[6/10] unparseable and wrong-schema output are not reports"
for f in badjson wrongschema; do
  MQ_AGENT_BIN="$TMP/$f" python3 -c "
from hal.outcomes import read_transfer_status
r = read_transfer_status()
assert r.data is None and r.returncode != 0, r
"
done

echo "[7/10] human view shows state, counts and the last transfer verbatim"
out="$(MQ_AGENT_BIN="$TMP/drift" NO_COLOR=1 python3 hal/outcomes_view.py)"
for s in "drift" "source_only" "163" "recorded" "2026-11-30T12:00:00Z" "False" "rejected"; do
  grep -qF -- "$s" <<<"$out" || { echo "missing in view: $s" >&2; echo "$out" >&2; exit 1; }
done
out="$(MQ_AGENT_BIN="$TMP/unavailable" NO_COLOR=1 python3 hal/outcomes_view.py)"
grep -qF "ERROR-SENTINEL source store not found" <<<"$out" || { echo "$out" >&2; exit 1; }
out="$(MQ_AGENT_BIN="$TMP/future" NO_COLOR=1 python3 hal/outcomes_view.py)"
for s in STATE-SENTINEL LAST-SENTINEL LAST-ERROR-SENTINEL; do
  grep -qF -- "$s" <<<"$out" || { echo "missing in view: $s" >&2; echo "$out" >&2; exit 1; }
done

echo "[8/10] --json prints the producer's bytes exactly"
json_out="$(MQ_AGENT_BIN="$TMP/drift" python3 hal/outcomes_view.py --json)"
[[ "$json_out" == "$(cat "$TMP/drift.json")" ]] || { echo "--json re-serialized the report" >&2; exit 1; }

echo "[9/10] no report: stderr only, empty stdout"
set +e
missing_out="$(env -u MQ_AGENT_BIN HOME="$TMP/emptyhome" PATH="/usr/bin:/bin" python3 hal/outcomes_view.py --json 2>/dev/null)"
rc=$?
set -e
[[ "$rc" -eq 127 && -z "$missing_out" ]] || { echo "expected rc 127 and empty stdout, got $rc" >&2; exit 1; }

echo "[10/10] the transport constant matches consumes; no store access, no state logic"
python3 - <<'PY'
import json
from hal.outcomes import TRANSFER_STATUS_SCHEMA
consumes = json.load(open('.mq/repo-contract.json'))['compatibility']['consumes']
assert TRANSFER_STATUS_SCHEMA in consumes, (TRANSFER_STATUS_SCHEMA, consumes)
PY
if grep -nE 'route-outcomes|outcomes\.jsonl|MQ_AGENT_ROUTE_OUTCOMES|in-sync|"drift"' hal/outcomes.py hal/outcomes_view.py; then
  echo "outcomes view reads a store or interprets states itself" >&2
  exit 1
fi

echo "PASS: outcomes smoke"
