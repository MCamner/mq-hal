#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPYCACHEPREFIX="${TMPDIR:-/tmp}/mq-hal-pycache"

echo "SMOKE: exports"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# Sentinel report: a rejection reason, a failed refresh record with problems,
# and a future field at top level. mq-hal shows them; it concludes nothing.
cat >"$TMP/notready.json" <<'JSON'
{"schema":"mq.obsidian-export-status.v1","checked_at":"2026-12-01T00:00:00Z","consumer_ready":false,"reason":"REASON-SENTINEL stale: inbox","max_manifest_age_seconds":86400,"surfaces":[{"key":"index","generated_at":"2026-10-17T01:29:28Z","age_seconds":3922857},{"key":"inbox-sentinel","generated_at":null,"age_seconds":null}],"last_refresh":{"state":"recorded","record":{"schema":"export-refresh-status.v1","source":"mqobsidian-export","attempted_at":"2026-11-30T12:00:00Z","ok":false,"problems":["PROBLEM-SENTINEL"],"bundle_generated_at":"2026-10-17T01:29:28Z"},"error":null},"future_extension":{"opaque":true}}
JSON
cat >"$TMP/ready.json" <<'JSON'
{"schema":"mq.obsidian-export-status.v1","checked_at":"2026-12-01T00:00:00Z","consumer_ready":true,"reason":null,"max_manifest_age_seconds":86400,"surfaces":[{"key":"index","generated_at":"2026-12-01T00:00:00Z","age_seconds":0}],"last_refresh":{"state":"absent","record":null,"error":null}}
JSON
cat >"$TMP/invalid.json" <<'JSON'
{"schema":"mq.obsidian-export-status.v1","checked_at":"2026-12-01T00:00:00Z","consumer_ready":true,"reason":null,"max_manifest_age_seconds":86400,"surfaces":[],"last_refresh":{"state":"STATE-SENTINEL","record":null,"error":"ERROR-SENTINEL"}}
JSON

_fake() {
  # _fake <name> <body>
  cat >"$TMP/$1" <<FAKE
#!/usr/bin/env bash
set -euo pipefail
if [[ "\$*" != "obsidian exports status --json" ]]; then
  echo "unexpected mq-agent args: \$*" >&2
  exit 9
fi
$2
FAKE
  chmod +x "$TMP/$1"
}

_fake notready "cat '$TMP/notready.json'"
_fake ready "cat '$TMP/ready.json'"
_fake invalid "cat '$TMP/invalid.json'"
_fake crash "cat '$TMP/ready.json'; exit 1"
_fake slow "sleep 5"
_fake badjson "printf '%s\n' 'not json{'"
_fake wrongschema "printf '%s\n' '{\"schema\":\"mq.stack-provenance.v1\"}'"

echo "[1/10] syntax"
python3 -m py_compile hal/exports.py hal/exports_view.py

echo "[2/10] mq-agent missing — no report, rc 127"
env -u MQ_AGENT_BIN HOME="$TMP/emptyhome" PATH="/usr/bin:/bin" python3 -c "
from hal.exports import read_export_status
r = read_export_status()
assert r.data is None and r.returncode == 127 and not r.ok, r
"

echo "[3/10] timeout — no report, rc 124"
MQ_AGENT_BIN="$TMP/slow" python3 -c "
from hal.exports import read_export_status
r = read_export_status(timeout=1)
assert r.data is None and r.returncode == 124, r
"

echo "[4/10] a not-ready report is still a report, carried unchanged"
MQ_AGENT_BIN="$TMP/notready" python3 -c "
from hal.exports import read_export_status
r = read_export_status()
assert r.ok and r.returncode == 0, r
assert r.data['consumer_ready'] is False
assert r.data['future_extension'] == {'opaque': True}, r.data
"

echo "[5/10] non-zero exit is not a report, even with stdout"
MQ_AGENT_BIN="$TMP/crash" python3 -c "
from hal.exports import read_export_status
r = read_export_status()
assert r.data is None and r.returncode == 1, r
"

echo "[6/10] unparseable and wrong-schema output are not reports"
for f in badjson wrongschema; do
  MQ_AGENT_BIN="$TMP/$f" python3 -c "
from hal.exports import read_export_status
r = read_export_status()
assert r.data is None and r.returncode != 0, r
"
done

echo "[7/10] human view shows the verdict, reason, ages and refresh record verbatim"
out="$(MQ_AGENT_BIN="$TMP/notready" NO_COLOR=1 python3 hal/exports_view.py)"
for s in "consumer ready" "no" "REASON-SENTINEL stale: inbox" "86400" "inbox-sentinel" "3922857" \
         "recorded" "2026-11-30T12:00:00Z" "PROBLEM-SENTINEL" "2026-10-17T01:29:28Z"; do
  grep -qF -- "$s" <<<"$out" || { echo "missing in view: $s" >&2; echo "$out" >&2; exit 1; }
done
out="$(MQ_AGENT_BIN="$TMP/invalid" NO_COLOR=1 python3 hal/exports_view.py)"
for s in STATE-SENTINEL ERROR-SENTINEL; do
  grep -qF -- "$s" <<<"$out" || { echo "missing in view: $s" >&2; echo "$out" >&2; exit 1; }
done

echo "[8/10] --json prints the producer's bytes exactly; exit code is mq-agent's"
json_out="$(MQ_AGENT_BIN="$TMP/notready" python3 hal/exports_view.py --json)"
[[ "$json_out" == "$(cat "$TMP/notready.json")" ]] || { echo "--json re-serialized the report" >&2; exit 1; }

echo "[9/10] no report: stderr only, empty stdout"
set +e
missing_out="$(env -u MQ_AGENT_BIN HOME="$TMP/emptyhome" PATH="/usr/bin:/bin" python3 hal/exports_view.py --json 2>/dev/null)"
rc=$?
set -e
[[ "$rc" -eq 127 && -z "$missing_out" ]] || { echo "expected rc 127 and empty stdout, got $rc" >&2; exit 1; }

echo "[10/10] the transport constant matches what the repo declares it consumes; no vault access"
python3 - <<'PY'
import json
from hal.exports import EXPORT_STATUS_SCHEMA
consumes = json.load(open('.mq/repo-contract.json'))['compatibility']['consumes']
assert EXPORT_STATUS_SCHEMA in consumes, (
    f'hal/exports.py expects {EXPORT_STATUS_SCHEMA!r}, '
    f'but .mq/repo-contract.json consumes {consumes!r}'
)
PY
if grep -nE 'exports/|truth-export-index|MQ_OBSIDIAN_DIR|max_manifest_age_seconds *[<>=]' hal/exports.py hal/exports_view.py; then
  echo "exports view reads the vault or judges freshness itself" >&2
  exit 1
fi

echo "PASS: exports smoke"
