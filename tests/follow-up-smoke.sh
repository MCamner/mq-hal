#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPYCACHEPREFIX="${TMPDIR:-/tmp}/mq-hal-pycache"

echo "SMOKE: follow-up"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# Report: a waiting task with real contract values, a stopped task with a
# report and future (SENTINEL) state, outcome, reason and finding code, a
# truncated list with per-state counts, an unreadable record, entries that are
# not objects, a control character and a future top-level field. mq-hal shows
# them; it concludes nothing.
cat >"$TMP/busy.json" <<'JSON'
{"schema":"mq.follow-up-status.v1","generated_at":"2026-12-10T12:00:00Z","overall":"OVERALL-SENTINEL","scheduler":{"state":"SCHED-SENTINEL","interval_seconds":300,"registered_at":"2026-12-10T08:00:00Z"},"heartbeat":{"started_at":"2026-12-10T11:55:00Z","finished_at":"2026-12-10T11:55:04Z","observations":2,"deliveries_attempted":1,"problems":0},"notifications":{"macos_notification":"2026-12-10T09:00:00Z"},"task_counts":{"waiting_external":1,"needs_operator":30,"STATE-SENTINEL":1},"tasks":[{"task_id":"task-waiting-sentinel","state":"waiting_external","repo":"owner/repo-sentinel","pull_request":491,"head_sha":"0123456789abcdef0123456789abcdef01234567","completion":"pr_merged","checks_used":3,"max_checks":20,"updated_at":"2026-12-10T11:55:00Z","next_check_at":"2026-12-10T12:05:00Z","deadline":"2026-12-11T08:00:00Z","last_observed_at":"2026-12-10T11:55:02Z","last_outcome":"checks_passed","last_reason":"awaiting_merge","report_id":null,"deliveries":{}},{"task_id":"task-stopped-sentinel","state":"STATE-SENTINEL","repo":"owner/other-sentinel","pull_request":7,"head_sha":"89abcdef0123456789abcdef0123456789abcdef","completion":"main_verified","checks_used":20,"max_checks":20,"updated_at":"2026-12-10T10:00:00Z","next_check_at":null,"deadline":"2026-12-10T20:00:00Z","last_observed_at":"2026-12-10T09:59:00Z","last_outcome":"OUTCOME-SENTINEL","last_reason":"REASON-SENTINEL\u001b[2J","report_id":"r0123456789abcdef0123456789abcdef","deliveries":{"macos_notification":"DELIVERY-SENTINEL"}},"TASK-STRING-SENTINEL"],"tasks_truncated":true,"unavailable":["task-unreadable-sentinel"],"deliveries":{"pending":1,"delivered":4,"failed":2,"overdue":3},"findings":[{"code":"FINDING-SENTINEL","severity":"SEVERITY-SENTINEL","task_id":"task-waiting-sentinel","count":null},{"code":"delivery_failed","severity":"warning","task_id":null,"count":2},"FINDING-STRING-SENTINEL"],"future_extension":{"opaque":true}}
JSON
cat >"$TMP/empty.json" <<'JSON'
{"schema":"mq.follow-up-status.v1","generated_at":"2026-12-10T12:00:00Z","overall":"ok","scheduler":{"state":"disabled","interval_seconds":null,"registered_at":null},"heartbeat":null,"notifications":{},"task_counts":{},"tasks":[],"tasks_truncated":false,"unavailable":[],"deliveries":{"pending":0,"delivered":0,"failed":0,"overdue":0},"findings":[{"code":"scheduler_disabled","severity":"info","task_id":null,"count":null}]}
JSON

_fake() {
  # _fake <name> <body>
  cat >"$TMP/$1" <<FAKE
#!/usr/bin/env bash
set -euo pipefail
if [[ "\$*" != "follow-up status --json" ]]; then
  echo "unexpected mq-agent args: \$*" >&2
  exit 9
fi
$2
FAKE
  chmod +x "$TMP/$1"
}

_fake busy "cat '$TMP/busy.json'"
_fake empty "cat '$TMP/empty.json'"
_fake crash "cat '$TMP/empty.json'; exit 1"
_fake slow "sleep 5"
_fake badjson "printf '%s\n' 'not json{'"
_fake wrongschema "printf '%s\n' '{\"schema\":\"mq.follow-up-report.v1\"}'"

echo "[1/10] syntax"
python3 -m py_compile hal/follow_up.py hal/follow_up_view.py

echo "[2/10] mq-agent missing — no report, rc 127"
env -u MQ_AGENT_BIN HOME="$TMP/emptyhome" PATH="/usr/bin:/bin" python3 -c "
from hal.follow_up import read_follow_up_status
r = read_follow_up_status()
assert r.data is None and r.returncode == 127 and not r.ok, r
"

echo "[3/10] timeout — no report, rc 124"
MQ_AGENT_BIN="$TMP/slow" python3 -c "
from hal.follow_up import read_follow_up_status
r = read_follow_up_status(timeout=1)
assert r.data is None and r.returncode == 124, r
"

echo "[4/10] a report with problems is still a report, carried unchanged"
MQ_AGENT_BIN="$TMP/busy" python3 -c "
from hal.follow_up import read_follow_up_status
r = read_follow_up_status()
assert r.ok and r.returncode == 0, r
assert r.data['overall'] == 'OVERALL-SENTINEL'
assert r.data['future_extension'] == {'opaque': True}, r.data
"

echo "[5/10] non-zero exit is not a report, even with stdout"
MQ_AGENT_BIN="$TMP/crash" python3 -c "
from hal.follow_up import read_follow_up_status
r = read_follow_up_status()
assert r.data is None and r.returncode == 1, r
"

echo "[6/10] unparseable and wrong-schema output are not reports"
for f in badjson wrongschema; do
  MQ_AGENT_BIN="$TMP/$f" python3 -c "
from hal.follow_up import read_follow_up_status
r = read_follow_up_status()
assert r.data is None and r.returncode != 0, r
"
done

echo "[7/10] human view shows tasks, last observation, obstacles and reports verbatim"
out="$(MQ_AGENT_BIN="$TMP/busy" NO_COLOR=1 python3 hal/follow_up_view.py)"
for s in OVERALL-SENTINEL SCHED-SENTINEL "300" "2026-12-10T11:55:04Z" \
         task-waiting-sentinel waiting_external "owner/repo-sentinel#491" "3/20" pr_merged \
         "2026-12-10T12:05:00Z" "2026-12-10T11:55:02Z" checks_passed awaiting_merge \
         task-stopped-sentinel STATE-SENTINEL "owner/other-sentinel#7" OUTCOME-SENTINEL \
         'REASON-SENTINEL\x1b[2J' r0123456789abcdef0123456789abcdef \
         "macos_notification=DELIVERY-SENTINEL" "needs_operator=30" "STATE-SENTINEL=1" \
         TASK-STRING-SENTINEL FINDING-STRING-SENTINEL \
         FINDING-SENTINEL SEVERITY-SENTINEL delivery_failed \
         task-unreadable-sentinel truncated "pending 1" "failed 2" "overdue 3"; do
  grep -qF -- "$s" <<<"$out" || { echo "missing in view: $s" >&2; echo "$out" >&2; exit 1; }
done
if [[ "$out" == *$'\x1b'* ]]; then echo "a producer control character reached the terminal" >&2; exit 1; fi
out="$(MQ_AGENT_BIN="$TMP/empty" NO_COLOR=1 python3 hal/follow_up_view.py)"
for s in disabled scheduler_disabled "no follow-up tasks"; do
  grep -qF -- "$s" <<<"$out" || { echo "missing in view: $s" >&2; echo "$out" >&2; exit 1; }
done

echo "[8/10] --json prints the producer's bytes exactly; exit code is mq-agent's"
json_out="$(MQ_AGENT_BIN="$TMP/busy" python3 hal/follow_up_view.py --json)"
[[ "$json_out" == "$(cat "$TMP/busy.json")" ]] || { echo "--json re-serialized the report" >&2; exit 1; }
MQ_AGENT_BIN="$TMP/busy" NO_COLOR=1 bin/mq-hal follow-up >/dev/null \
  || { echo "bin/mq-hal follow-up did not exit 0 for a report" >&2; exit 1; }

echo "[9/10] no report: stderr only, empty stdout"
set +e
missing_out="$(env -u MQ_AGENT_BIN HOME="$TMP/emptyhome" PATH="/usr/bin:/bin" python3 hal/follow_up_view.py --json 2>/dev/null)"
rc=$?
set -e
[[ "$rc" -eq 127 && -z "$missing_out" ]] || { echo "expected rc 127 and empty stdout, got $rc" >&2; exit 1; }

echo "[10/10] the transport constant matches what the repo declares it consumes; no store access"
python3 - <<'PY'
import json
from hal.follow_up import FOLLOW_UP_STATUS_SCHEMA
consumes = json.load(open('.mq/repo-contract.json'))['compatibility']['consumes']
assert FOLLOW_UP_STATUS_SCHEMA in consumes, (
    f'hal/follow_up.py expects {FOLLOW_UP_STATUS_SCHEMA!r}, '
    f'but .mq/repo-contract.json consumes {consumes!r}'
)
PY
# mq-hal never opens mq-agent's store and never runs a mutating follow-up verb.
if grep -nE '\.mq/follow-up|MQ_FOLLOW_UP_ROOT|"(run|create|cancel|pause|resume|register|enable)"' \
     hal/follow_up.py hal/follow_up_view.py; then
  echo "follow-up view reads the store or calls a mutating verb" >&2
  exit 1
fi

echo "PASS: follow-up smoke"
