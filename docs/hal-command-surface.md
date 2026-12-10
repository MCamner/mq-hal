# HAL Command Surface

Reference for every command exposed through `mq-hal` and `mqlaunch hal`.

Each entry lists: what it does, which backend it calls, whether it is read-only, and whether it writes to session memory.

Main operator commands share `mq.feedback.v1`. Human and JSON output use
`PASS`, `WARN`, `FAIL`, `SKIPPED`, or `UNAVAILABLE`. Actionable results include
a non-executing `next_action` with its command, safety class, and confirmation
requirement. The schema is `schemas/feedback.schema.json`.

---

## OBSERVE

### `brief`

Quick status snapshot of a configured repo.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal brief` |
| `mqlaunch` | `mqlaunch hal brief` |
| Backend | `scripts/brief.py` |
| Read-only | Yes |
| Memory write | Yes (saves `brief` event on success) |
| Flags | `--repo`, `--json`, `--sample`, `--no-memory` |

Collects: git branch/dirty state, doctor health, CI runs, latest release, last session note. Derives a next-step recommendation.

---

### `audit`

Publish quality and README quality audit via `repo-signal`.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal audit` |
| `mqlaunch` | `mqlaunch hal audit` |
| Backend | `scripts/audit.py` |
| Read-only | Yes |
| Memory write | Yes (saves `audit` event on success) |
| Flags | `--repo`, `--json`, `--sample`, `--no-memory` |
| Requires | `repo-signal` (falls back gracefully if missing) |

Runs `repo-signal publish-checklist --format json` and `repo-signal readme-score`. Derives overall status: `ready` / `needs_review` / `not_ready`. Prints actionable recommendation.

---

### `stack-status`

Operator stack overview from `mq-agent stack cockpit --json`.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal stack-status` |
| Alias | `mq-hal stack` / `mq-hal status` / `mq-hal status-stack` |
| Backend | `scripts/stack_status.py`, `hal/stack.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--sample`, `--legacy` |

Default input: `mq-agent stack cockpit --json`. JSON output preserves the
mq-agent cockpit payload instead of creating a separate mq-hal stack contract.

Legacy fallback: when cockpit data is unavailable, text output falls back to the
pre-v1.3 local collector for `mq-hal`, `mqlaunch`, `repo-signal`, optional
`bridget`, configured repos, and mq-mcp runtime visibility. Use `--legacy` to
force the old local collector.

This command does not execute repairs and does not write session memory.

---

### `release-brief`

Release readiness summary before tagging.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal release-brief` |
| `mqlaunch` | `mqlaunch hal release-brief` |
| Backend | `scripts/release_brief.py` |
| Read-only | Yes |
| Memory write | Yes (saves `release_brief` event on success) |
| Flags | `--repo`, `--json`, `--sample`, `--no-memory`, `--skip-gh`, `--skip-doctor`, `--skip-release-check` |

Checks: VERSION, CHANGELOG entry, README version reference, git tree cleanliness, CI status, latest GitHub release, doctor summary, release-check. Derives overall: `ready` / `needs_review` / `not_ready`.

---

### `release`

Read-only release control center from `mq-agent stack release-check --json`.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal release` |
| Backend | `hal/release.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--sample` |
| Subcommands | `gates`, `blockers` |

Shows repo, version, ready state, release score, blockers, and gate status
across the MQ stack. JSON output preserves the mq-agent release-check payload
instead of creating a separate mq-hal release contract.

This command does not run release checks itself, publish releases, create tags,
or write memory.

---

### `repo-status`

Read-only git repository state.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal repo-status` |
| `mqlaunch` | `mqlaunch hal repo-status` |
| Alias | `mq-hal repo` / `mqlaunch hal repo` |
| Backend | `scripts/repo_status.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--repo`, `--json`, `--sample` |

Shows: branch, dirty/clean state, changed file preview, recent commits, latest tags. Safe next-step recommendation.

---

### `ci`

GitHub Actions status.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal ci` |
| `mqlaunch` | `mqlaunch hal ci` |
| Alias | `mqlaunch hal ci-status` |
| Backend | `scripts/ci_status.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--repo`, `--json`, `--sample`, `--limit` |

Calls `gh run list`. Shows recent run conclusions. Safe next-step recommendation.

---

### `doctor-summary`

Local system health summary.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal doctor-summary` |
| `mqlaunch` | `mqlaunch hal doctor` |
| Backend | `scripts/doctor_summary.py` |
| Read-only | Yes |
| Memory write | Yes (saves `doctor_summary` event) |
| Flags | `--repo`, `--json`, `--sample`, `--no-memory`, `--no-ai` |

Runs `mqlaunch doctor --json`, parses health data. Can use Ollama for a natural-language summary (`--no-ai` to skip).

---

### `timeline`

Compact session event history.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal timeline` |
| `mqlaunch` | `mqlaunch hal timeline` |
| Backend | `scripts/timeline.py` |
| Read-only | Yes (reads memory only) |
| Memory write | No |
| Flags | `--repo`, `--type`, `--limit`, `--details`, `--json` |

Reads `~/.mq-hal/session.jsonl`. Renders a table of event type, repo, time, and status. `--details` adds payload excerpts.

---

### `history`

Read-only trend view for stack score, brain growth, release history, and
approved mq-agent stack-loop execution attempts.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal history` |
| Backend | `hal/history.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--sample`, `--mq-agent-root`, `--brain-root` |

Reads local history from `~/.mq-agent/` and the mqobsidian vault. It scans
stack/cockpit JSON or JSONL files for scores, counts dated brain files, and
lists release-related notes.

For loop history it reads
`$MQ_AGENT_STATE_DIR/stack-loop-history.jsonl` (default `~/.mq-agent`) for
`mq_stack_loop_audit.v1` records. Invalid JSON, incomplete v1 records,
unapproved records and unknown schema versions are ignored. JSON output adds a
`loop_audit` array with `date`, `action`, `outcome`, `rollback_status` and an
optional `repo`; mq-hal never writes this file.

---

### `alerts`

Read-only alert list derived from the operator dashboard.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal alerts` |
| Backend | `hal/history.py --alerts` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--sample` |

Alerts reuse the dashboard's stack, release, brain, and runtime summaries. The
command reports warnings and blockers but does not route or fix anything.

---

### `changes`

What changed since the previous check: new, resolved, persisting, and
unverified problems.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal changes` |
| Backend | `hal/changes.py` |
| Read-only | Yes for checked systems; writes a local snapshot |
| Memory write | No |
| Flags | `--since last\|PATH`, `--current PATH`, `--no-save`, `--json`, `--sample` |

Runs the dashboard collectors and flattens their JSON into checks with stable
IDs: `surface:<name>`, `stack:<repo>:<gate\|contract\|status>`,
`release:<repo>`, `release:<repo>:gate:<name>`, `runtime:<service>` and
`runtime:<service>:<check>`. Each check carries its status, detail, and source
command. The result is compared with the previous snapshot and saved to
`$MQ_HAL_STATE_DIR/changes/` (default `~/.mq-hal`, newest 20 kept).

- `new`: a problem that did not exist before or got worse (`WARN` -> `FAIL`).
- `resolved`: a previous problem that now reports `PASS`.
- `persisting`: a problem that remains at the same or a lower severity.
- `unverified`: a previous problem with no current data (missing or
  `SKIPPED`). Missing data is never counted as resolved.

When a whole surface is `UNAVAILABLE`, its per-component checks are not
recorded, so earlier problems in that surface show up as `unverified`. The
first run records a baseline and reports `SKIPPED`. `--current` reads a
snapshot file instead of running checks (tests, offline comparison);
`--sample` never saves. JSON uses `mq_hal.changes.v1` with an attached
`mq.feedback.v1` whose `next_action` is a read-only command. No model is
called.

---

### `actions`

What mq-hal itself ran, cancelled or refused.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal actions` |
| Backend | `scripts/action_log.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--last N`, `--repo NAME`, `--source router\|execute\|open\|fix`, `--outcome executed\|cancelled\|refused\|internal\|error`, `--json` |

Every routed prompt (`mq-hal "..."`), every `execute` step, and every
confirmed `open` or `fix` appends one `mq_hal.action.v1` line to
`$MQ_HAL_STATE_DIR/actions.jsonl` (default `~/.mq-hal`, newest 1000 kept).
An entry records source, intent, repo, routing (`ai` or `deterministic`),
prompt, command, cwd, confirmation (`not_required`, `accepted`, `cancelled`),
outcome, exit code and duration. Prompts and command arguments pass through
the learn-layer secret redaction before write.

- `executed`: a command was started; the exit code is its result (127 when
  the binary was not found).
- `cancelled`: the operator declined the confirmation prompt.
- `refused`: the router rejected the intent or failed before running a
  command.
- `internal`: a read-only intent answered without a subprocess (`pwd`,
  `list_repos`, `repo_tree`).
- `error`: a required tool was missing (`fix` without `mqlaunch`).

`--raw-intent`, `--explain-intent` and preview runs without `--confirm` are
not recorded because nothing runs. If the ledger cannot be written, the
command still runs and a `WARN: action ledger not written` line goes to
stderr. JSON uses `mq_hal.actions.v1`. No model is called.

---

### `next`

Show the next suggested operator action from release blockers or dashboard
alerts.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal next` |
| Backend | `hal/operator_actions.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--sample` |

Example output:

```text
BLOCKER:
CHANGELOG missing

Action:
open CHANGELOG.md
```

---

### `fix`

Route a blocker to the existing `mqlaunch fix` tool.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal fix "CHANGELOG missing"` |
| Backend | `hal/operator_actions.py --command fix` |
| Read-only | Preview by default |
| Memory write | No |
| Flags | `--json`, `--sample`, `--confirm` |

Without `--confirm`, prints the route it would use. With `--confirm`, runs
`mqlaunch fix <blocker>` and reports `DONE` or the underlying non-zero exit
status.

---

### `open`

Open a suggested file or explicit target in the selected repo.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal open CHANGELOG.md --repo mq-hal` |
| Backend | `hal/operator_actions.py --command open` |
| Read-only | Preview by default |
| Memory write | No |
| Flags | `--repo`, `--json`, `--sample`, `--confirm` |

Paths are constrained to the selected repo. Without `--confirm`, prints the
resolved editor command. With `--confirm`, opens via `$VISUAL`, `$EDITOR`,
`code`, `open`, or `nano`, then reports `DONE` or the editor's non-zero exit
status.

---

## INSTALL

### `version`

Show the installed mq-hal version and root path.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal version` |
| Alias | `mq-hal --version` |
| Backend | `scripts/version.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json` |

---

### `config-check`

Validate local mq-hal configuration files.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal config-check` |
| Alias | `mq-hal config` |
| Backend | `scripts/config_check.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--strict` |

Checks `config/repos.json`, `config/models.json`, and `config/tools.json`.
Without `--strict`, missing configured repo paths are warnings so a fresh
checkout can still validate its bundled config shape.

---

### `update`

Preview or run a fast-forward update for this checkout.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal update` |
| Alias | `mq-hal upgrade` |
| Backend | `scripts/update.py` |
| Read-only | Dry-run by default |
| Memory write | No |
| Flags | `--json`, `--confirm` |

Without `--confirm`, prints the command it would run. With `--confirm`, runs
`git pull --ff-only` in the mq-hal checkout.

---

## VISUAL

### `analyze-diagram`

Read-only architecture diagram observations.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal analyze-diagram architecture.png` |
| Backend | `scripts/visual_hal.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--sample` |

Reports visual file metadata, architecture observations, trust-boundary
prompts, and a draft YAML block. If `mq-image-analyze` is installed locally,
its output is captured as read-only context.

---

### `review-ui`

Read-only UI screenshot critique.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal review-ui screenshot.png` |
| Backend | `scripts/visual_hal.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--sample` |

Focuses on hierarchy, spacing, labels, scanability, visible state, and unclear
feedback. It does not infer executable commands from pixels.

---

### `architecture-brief`

Read-only architecture brief draft from visual input.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal architecture-brief architecture.png` |
| Backend | `scripts/visual_hal.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--sample` |

Summarizes likely architecture intent, actors, boundaries, and unknowns as
observations plus draft YAML. Output is never treated as router intent.

---

## PLAN

### `plan`

Create a structured local plan for a goal.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal plan "goal"` |
| Backend | `scripts/planner.py` |
| Read-only | Yes (generates a plan only) |
| Memory write | No |
| Flags | `--json`, `--out <file>`, `--no-ai`, `--sample`, `--model <profile>` |

Uses Ollama when available and falls back to a deterministic stub plan with
`--no-ai` or when the model is unavailable. Local only: `plan` holds no import
of the provider transport, so no flag and no config edit sends a goal off the
machine.

---

### `code-plan`

Ask a named external provider for a plan.
**This command sends data off the machine.**

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal code-plan --provider openai --repo mq-hal "goal"` |
| Backend | `scripts/code_plan.py` → `hal/provider.py` |
| Read-only | Yes (generates a plan only) |
| Memory write | No |
| Network | Yes — `https://api.openai.com/v1`, fixed in code |
| Flags | `--provider <name>` (required), `--repo <name>` (required), `--model <name>`, `--json` |

`--provider` has no default. A request that does not name a provider is not
made, and there is no configuration that turns any other command into this one:
`docs/CLOUD_PROVIDER_BOUNDARY.md` rule 2 puts cloud execution in the command
surface rather than in a model profile.

What is sent: the system instructions in `prompts/code-plan.txt`, the one
repository name given to `--repo`, and the goal. Not the configured repo list,
not the active repo, not a path. Every request writes one metadata-only line to
stderr before the transfer begins:

```text
cloud egress: provider=openai model=gpt-5.4-mini kind=code-plan bytes=1832
```

The credential is `OPENAI_API_KEY`, read from the process environment only.

The answer is required to be a plan in the same format `mq-hal plan` produces,
so a cloud plan and a local one can be read side by side and both are accepted
by `mq-hal critic`. The provider's strict JSON-schema mode has rules the local
format is not written to — every object must carry
`additionalProperties: false`, and every property must be listed in `required`
— so `code_plan.py` derives a narrowed copy of `planner.PLAN_SCHEMA` for the
request. The local format is not edited to satisfy a remote validator, and the
narrowing only removes freedom: what comes back is still a plan by the local
definition.

Exit codes follow the contract, and the precise failure state is in the message
and in `--json` rather than in the code:

| Code | Meaning |
| --- | --- |
| 0 | a plan was returned and matched the schema |
| 2 | invocation error — no provider named, no goal, unknown provider |
| 3 | `credential-missing` — nothing left the machine |
| 4 | `transport-unavailable`, `provider-http-error`, `response-invalid` or `schema-invalid` |

Exit 3 and exit 4 differ in whether anything was transferred: exit 3 fails
before network I/O and writes no egress line.

---

### `critic`

Review a saved plan for safety and completeness.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal critic plan.json` |
| Backend | `scripts/critic.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--sample` |

Checks rollback, validation, confirmation flags, dangerous commands, known
repos, scope, step count, and visible test/validation coverage. Returns non-zero
when the verdict is `FAIL`.

---

### `execute`

Execute a validated plan step by step.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal execute plan.json --confirm` |
| Backend | `scripts/executor.py` |
| Read-only | No |
| Memory write | No |
| Flags | `--confirm`, `--skip-critic` |

Without `--confirm`, prints a dry-run preview. With `--confirm`, runs a
pre-flight critic check and refuses plans with a `FAIL` verdict. Commands are
parsed with `shlex`, shell operators are refused, and steps marked
`requires_confirm` ask again before running. `--skip-critic` is intended only
for local debugging; command-level shell-operator checks still apply.

---

### `model-status`

Check configured Ollama model availability and latency.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal model-status` |
| Backend | `scripts/model_status.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--sample`, `--profile <name>` |

Calls Ollama's local `/api/tags` endpoint, reports reachability, response
latency, and whether each configured profile model is installed. `--sample`
uses deterministic data for smoke tests.

---

### `model-test`

Run a tiny structured generation test against Ollama.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal model-test` |
| Backend | `scripts/model_test.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--sample`, `--profile <name>` |

Requests a minimal JSON response from the selected profile and verifies that it
matches the expected shape. `--sample` uses deterministic data for smoke tests.

---

### `fix-doctor`

Safe repair plan from the last doctor summary.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal fix-doctor` |
| `mqlaunch` | `mqlaunch hal fix-doctor` |
| Backend | `scripts/fix_planner.py` |
| Read-only | Yes (generates plan only, never executes) |
| Memory write | Yes (saves `fix_plan` event) |
| Flags | `--repo`, `--json`, `--no-memory`, `--no-ai` |

Reads the latest doctor summary from memory. Generates copy-paste shell commands for inspection and verification. Never runs repairs automatically.

---

## MEMORY

### `index`

Build local repo memory for a configured repository.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal index mq-hal` |
| Backend | `scripts/repo_memory.py index` |
| Read-only | No (writes local index under `~/.mq-hal/repo_memory/`) |
| Memory write | Yes |
| Flags | `--json`, `--embeddings`, `--embedding-model <name>` |

Indexes text files only, skips cache/build folders, and never mutates the
repository. `--embeddings` optionally asks local Ollama for embeddings; the
default index is deterministic lexical memory.

---

### `search`

Search indexed repo memory.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal search roadmap --repo mq-hal` |
| Backend | `scripts/repo_memory.py search` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--repo <name>`, `--limit <n>`, `--json` |

---

### `ask-repo`

Answer from indexed repo memory context.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal ask-repo "what changed in v0.14" --repo mq-hal` |
| Backend | `scripts/repo_memory.py ask-repo` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--repo <name>`, `--limit <n>`, `--json` |

This is deterministic retrieval, not autonomous reasoning. It returns grounded
context from indexed files and does not invent beyond the local index.

---

### `repo-map`

Summarize indexed repo memory structure.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal repo-map --repo mq-hal` |
| Backend | `scripts/repo_memory.py repo-map` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--repo <name>`, `--json` |

Shows indexed directories and knowledge tags such as architecture, roadmap,
release-history, tests, and implementation.

---

### `session`

Display local session memory.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal session` |
| `mqlaunch` | `mqlaunch hal session` |
| Backend | `scripts/session_memory.py session` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--repo`, `--type`, `--limit`, `--json` |

---

### `last`

Show the most recent memory event.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal last` |
| `mqlaunch` | `mqlaunch hal last` |
| Backend | `scripts/session_memory.py last` |
| Read-only | Yes |
| Memory write | No |

---

### `remember`

Save a note to session memory.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal remember "text"` |
| `mqlaunch` | `mqlaunch hal remember "text"` |
| Backend | `scripts/session_memory.py remember` |
| Read-only | No |
| Memory write | Yes (saves `note` event) |

---

### `memory-path`

Print the path to the session memory file.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal memory-path` |
| `mqlaunch` | `mqlaunch hal memory-path` |
| Backend | `scripts/session_memory.py path` |
| Read-only | Yes |
| Memory write | No |

---

### `brain`

Read-only control center for mqobsidian and local HAL memory exports.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal brain` |
| Backend | `hal/brain.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--sample`, `--root` |
| Subcommands | `health`, `recent`, `search`, `ingest-url`, `open`, `sync-status` |

Checks folders under the mqobsidian root: `memory/`, `learn/`, `truth/`, and
`reviews/`. The root is resolved from `MQ_HAL_BRAIN_DIR`, `MQOBSIDIAN_PATH`,
`MQ_OBSIDIAN_PATH`, common home-directory candidates, then `MQ_HAL_STATE_DIR`.

This command only reads, summarizes, displays, and searches existing notes and
exports by default. `ingest-url` bridges to Defuddle with
`defuddle parse <url> --md`, previews by default, and writes only with
`--confirm`. URLs ending in `.md` are rejected because the Defuddle skill says
to fetch Markdown directly. If the Obsidian CLI is available and Obsidian is
open, `open` bridges to `obsidian read`, while `sync-status` bridges to
`obsidian property:set` and requires `--confirm`.

---

### `context`

Read-only Context Pack Status for the mqobsidian token-reduction layer.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal context` |
| Backend | `hal/context.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--sample`, `--root`, `--no-budget` |
| Subcommands | `status`, `latest-pack`, `budget`, `open` |

Reports whether the mqobsidian context-compression scaffold is present and
healthy. The root is resolved from `--root`, then `MQOBSIDIAN_PATH`, then
`~/mqobsidian`. It checks `docs/context-budget.md`,
`docs/roadmap-token-reduction.md`, `schemas/context-pack.v1.json`,
`templates/context-pack.md`, `examples/sanitized-context-pack.md`,
`scripts/check-token-budget.py`, and the latest task pack at
`.mq/context/task-pack.md` (reading its `target:` for Codex/Claude readiness).

`status` (the default) and `budget` delegate the token-budget verdict to
mqobsidian's `scripts/check-token-budget.py`; pass `--no-budget` to skip it.
If mqobsidian is missing the overall status is `WARN`, never `FAIL`. `open`
previews a file strictly inside the mqobsidian root and refuses any path that
escapes it.

This command never generates context packs and never writes to mqobsidian.
Pack generation belongs to `mq-agent`; durable schemas, templates, examples,
and token-budget rules belong to `mqobsidian`.

---

### `route`

Read-only control room for the `mq-agent` local-first model router.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal route [status, inspect, history, accuracy, explain]` |
| Backend | `hal/route.py` |
| Read-only | Yes |
| Memory write | No |
| JSON schema | `schemas/model_route_status.schema.json` |

`status` reads versioned decision and aggregate report contracts from
`mq-agent`; it also reads `mq-agent models doctor --no-smoke --json` for
Ollama availability. `inspect "<task>"` exposes mq-agent reason codes and
escalation conditions without calling a model. `accuracy` divides accepted
outcomes by verified outcomes only and applies no local promotion threshold.

`history` lists the newest 20 recorded outcomes from
`mq-agent route history --json`, keeping attempted, answered, schema-valid and
verified separate per run. `explain <decision-id>` filters the same contract to
one decision; a decision id can cover several runs, and `run_id` tells them
apart. Both return structured `WARN` when mq-agent does not serve
`mq.model-route-history.v1`, and when nothing matches. HAL never reads mq-agent
storage directly, never stores routing history, and never presents shadow
output as approved.

---

### `exports`

Read-only view of mqobsidian's canonical export bundle, as mq-agent's consumer
sees it.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal exports [--json]` |
| Backend | `hal/exports.py` (transport), `hal/exports_view.py` (presentation) |
| Read-only | Yes |
| Memory write | No |
| Consumes | `mq.obsidian-export-status.v1` from `mq-agent obsidian exports status --json` |

Shows whether mq-agent's consumer would accept the bundle (`consumer ready`),
the consumer's own rejection reason, the policy's maximum age, per-surface ages
and mqobsidian's last refresh record (state, time, outcome, problems). mq-hal
never reads the vault, applies no age threshold and maps no states: everything
is shown as mq-agent reported it. `--json` prints mq-agent's bytes unchanged.
When no report is obtained (mq-agent missing, crashed, timed out, or not
serving the contract) it prints only the transport error on stderr and exits
non-zero. A refresh is requested through `mq-agent obsidian exports refresh`,
not through mq-hal.

---

### `outcomes`

Read-only view of how far mq-agent's runtime routing-outcome store is from
mqobsidian's durable history.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal outcomes [--json]` |
| Backend | `hal/outcomes.py` (transport), `hal/outcomes_view.py` (presentation) |
| Read-only | Yes |
| Memory write | No |
| Consumes | `mq.route-outcome-transfer-status.v1` from `mq-agent route outcomes status --json` |

Shows mq-agent's state (`in-sync`, `drift` or `unavailable`), the counts the
write gate's check produced, and mqobsidian's last transfer record. mq-hal
never reads either store and maps no states; a future state prints verbatim.
`--json` prints mq-agent's bytes unchanged. When no report is obtained it
prints only the transport error on stderr and exits non-zero. A transfer is
requested through `mq-agent route outcomes transfer --confirm`, not through
mq-hal.

---

### `follow-up`

Read-only view of mq-agent's durable task follow-up (PR/CI watching).

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal follow-up [--json]` |
| Backend | `hal/follow_up.py` (transport), `hal/follow_up_view.py` (presentation) |
| Read-only | Yes |
| Memory write | No |
| Consumes | `mq.follow-up-status.v1` from `mq-agent follow-up status --json` |

Shows mq-agent's `overall`, the scheduler state and last run, delivery totals,
and per task: state, repo and pull request, checks used, the last observation
(time, outcome, reason), the next check, the report id and delivery status.
Unreadable records and findings print as listed. mq-hal never opens the
follow-up store, applies no staleness rule and maps no states; a future state,
reason or finding code prints verbatim. `--json` prints mq-agent's bytes
unchanged. When no report is obtained it prints only the transport error on
stderr and exits non-zero. Tasks are created, paused or cancelled through
`mq-agent follow-up`, and the scheduler through `mqlaunch follow-up`, not
through mq-hal.

---

### \`feedback\`

Read-only consumer of the authoritative mq-agent Feedback Engine.

| Property | Value |
|---|---|
| \`mq-hal\` | \`mq-hal feedback [status, report, inspect, compare, candidates]\` |
| \`mqlaunch\` | \`mqlaunch feedback ...\` |
| Backend | \`hal/feedback_view.py\` |
| Read-only | Yes |
| Memory write | No |
| Flags | \`--json\`, report also supports \`--task-class\` and \`--since\` |

HAL invokes \`mq-agent feedback ... --json\` and does not read
\`~/.mq/feedback\` directly. JSON output preserves mq-agent's bytes unchanged.
Human output displays the producer's health, verdict, evidence counts,
per-metric deltas, candidate state and the navigation command for candidate
review.

HAL does **not** map verdicts or reason codes into a local decision vocabulary.
An unknown future verdict is printed verbatim with neutral treatment. HAL does
not expose feedback run, candidate-state, purge, handoff or activation actions.

### `runtime`

Read-only control center for local runtime services.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal runtime` |
| Backend | `hal/runtime.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--sample`, `--details` |
| Subcommands | `services` |

Checks `Ollama`, `mq-mcp`, `GitHub`, and `brain`. Health statuses are
normalized to `RUNNING`, `WARN`, or `DOWN`; `runtime services` includes the
individual health checks behind each service.

---

### `provenance`

Shows the runtime provenance record produced by `mq-agent`: which code each
component of the stack is actually running.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal provenance` |
| Backend | `hal/provenance_view.py` (transport: `hal/provenance.py`) |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json` |
| Subcommands | — |

`mq-agent` owns `mq.stack-provenance.v1` — the observations, the comparisons,
the reason codes, the status and the remediation. This command shows that
record and derives nothing from it. There is no reason-to-status map, no
reason-to-action map, and no severity table keyed on reason codes in `mq-hal`.

Colour keys on the `status` the record supplies, never on a reason code. An
unfamiliar future status prints verbatim with neutral styling, and an
unfamiliar future reason code prints verbatim, so new vocabulary from
`mq-agent` degrades to plain text instead of crashing or being translated.

Four kinds of absence are kept apart, because they are different answers:

| Record | Shown as |
|---|---|
| `installed` is `null` | `not observed` |
| `identity_quality` is `unknown` | `identity unknown` |
| probe not attempted | `not asked` |
| probe attempted, not reachable | `asked — unreachable` |

Exit code is `0` whenever a record was obtained, whatever it says. `WARN`,
`FAIL` and `UNAVAILABLE` are `mq-agent`'s conclusions to report, not a gate
`mq-hal` invents; this is a view, not a check. Only a transport failure —
`mq-agent` missing, a timeout, a crash, unusable output — exits non-zero, and
it prints to stderr so the `--json` surface never carries an invented record.

`--json` prints the producer's own bytes unchanged rather than re-serializing
a document `mq-hal` does not own.

---

### `dashboard`

Terminal dashboard for the HAL operator layer.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal` / `mq-hal dashboard` |
| Backend | `hal/dashboard.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--json`, `--sample`, `--once`, `--no-clear` |
| Keys | `1` Stack, `2` Brain, `3` Release, `4` Runtime, `5` History, `6` Context, `a` Alerts, `b` Back, `r` Refresh, `q` Exit |

The dashboard summarizes Stack, Brain, Release, Runtime, History, and Alerts.
It reuses existing HAL readers and does not introduce a new stack, release, or
runtime contract. Its status line confirms refresh, back navigation, invalid
choices, and exit so the operator is never left guessing whether input was
accepted.

---

## DEBUG / AI

### Free prompt

Route a natural-language prompt through the Ollama intent router.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal "visa git status"` |
| `mqlaunch` | `mqlaunch hal "visa git status"` |
| Backend | `scripts/hal.py` |
| Read-only | Depends on routed action |
| Memory write | Depends on routed action |
| Requires | Ollama running locally |

---

### `--raw-intent`

Print the parsed JSON intent without executing it.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal --raw-intent "kör doctor"` |
| `mqlaunch` | `mqlaunch hal raw "kör doctor"` |
| Backend | `scripts/hal.py` |
| Read-only | Yes |
| Memory write | No |

---

### `--explain-intent`

Print the parsed JSON intent plus the resolved repo/path without executing it.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal --explain-intent "visa git status i repo-signal"` |
| Alias | `mq-hal --why "visa git status i repo-signal"` |
| Backend | `scripts/hal.py` |
| Read-only | Yes |
| Memory write | No |

---

### `--confirm`

Preview the resolved command and ask before running it.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal --confirm "kör doctor"` |
| Backend | `scripts/hal.py` |
| Read-only | Depends on confirmed action |
| Memory write | Yes (stores last prompt/intent before execution) |

---

### `--no-ai`

Use deterministic local routing without calling Ollama.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal --no-ai --raw-intent "visa git status i mq-hal"` |
| Backend | `scripts/hal.py` |
| Read-only | Depends on routed action |
| Memory write | Depends on routed action |

Used by smoke tests and as a fallback when Ollama is unavailable for simple prompts.

---

### `grep_repo`

Search a configured repository with safe `rg` arguments.

| Property | Value |
|---|---|
| Prompt | `mq-hal "hitta OLLAMA_MODEL i mq-hal"` |
| Routed command | `rg -n -- <query>` |
| Backend | `scripts/hal.py` |
| Read-only | Yes |
| Memory write | Yes (stores last prompt/intent) |

The router passes the query as an argument list, not a shell string.

---

### `run_test`

Run a detected safe test command for the selected repo.

| Property | Value |
|---|---|
| Prompt | `mq-hal "kör tester i mq-hal"` |
| Backend | `scripts/hal.py` |
| Read-only | No |
| Memory write | Yes (stores last prompt/intent) |

Detection order: `tests/smoke.sh`, `scripts/validate.sh`, `python3 -m pytest`, then `npm test`.

---

### `open_editor`

Open a file or directory under the selected repo in `$VISUAL`, `$EDITOR`, `code`, `open`, or `nano`.

| Property | Value |
|---|---|
| Prompt | `mq-hal "öppna README.md i mq-hal"` |
| Backend | `scripts/hal.py` |
| Read-only | No |
| Memory write | Yes (stores last prompt/intent) |

Paths are resolved under the selected repo and paths outside the repo are refused.

---

### `create_branch`

Create a new git branch in the selected repo after preview confirmation.

| Property | Value |
|---|---|
| Prompt | `mq-hal "skapa branch feature/demo i mq-hal"` |
| Routed command | `git checkout -b <branch>` |
| Backend | `scripts/hal.py` |
| Read-only | No |
| Memory write | Yes (stores last prompt/intent) |

Branch names are validated and the command always asks before running, even without `--confirm`.

---

### `--list-repos`

List all configured repos.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal --list-repos` |
| `mqlaunch` | `mqlaunch hal repos` |
| Backend | `scripts/hal.py` |
| Read-only | Yes |
| Memory write | No |

---

### `repo-status-json`

Structured repo state from `repo-signal inspect --json` and `doctor --json`.

| Property | Value |
|---|---|
| `mq-hal` | `mq-hal repo-status-json --repo <name>` |
| Backend | `scripts/repo_status_json.py` |
| Read-only | Yes |
| Memory write | No |
| Flags | `--repo`, `--sample` |

Stdout is JSON with `repo`, `path`, `inspect`, and `doctor`. Each collector
returns an `error` on failure, including an exit-code fallback when stderr is empty.
Unknown repositories exit 2. Sample mode does not run collectors.

CI in `brief` and `ci` is scoped to local HEAD, keeping the newest run per
workflow/event. No matching runs means unknown status, never green.
`ci --limit` bounds the number of HEAD runs queried (default 100).

---

## Memory behaviour summary

| Command | Writes memory |
|---|---|
| `brief` | Yes — `brief` event |
| `audit` | Yes — `audit` event |
| `stack-status` | No |
| `release-brief` | Yes — `release_brief` event |
| `repo-status` | No |
| `repo-status-json` | No |
| `ci` | No |
| `doctor-summary` | Yes — `doctor_summary` event |
| `timeline` | No |
| `fix-doctor` | Yes — `fix_plan` event |
| `session` | No |
| `last` | No |
| `remember` | Yes — `note` event |
| `memory-path` | No |
| `index` | Yes — local repo memory index |
| `search` | No |
| `ask-repo` | No |
| `repo-map` | No |
| `tools` | No |
| `models` | No |
| `model-status` | No |
| `model-test` | No |
| `plan` | No |
| `critic` | No |
| `execute` | No |
| Free prompt | Depends on action |
| `--raw-intent` | No |
| `--explain-intent` | No |
| `grep_repo` | Yes — last prompt/intent |
| `run_test` | Yes — last prompt/intent |
| `open_editor` | Yes — last prompt/intent |
| `create_branch` | Yes — last prompt/intent |

Feature event writes respect `--no-memory` and `MQ_HAL_DISABLE_MEMORY=1` where those flags exist.
The natural-language router also keeps the latest prompt/intent in `~/.mq-hal/state.json`
so short follow-ups can be routed with context.
