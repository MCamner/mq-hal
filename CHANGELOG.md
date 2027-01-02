# Changelog

<!-- markdownlint-disable MD013 -->

## [Unreleased]

### Added

- `mq-hal worker [--json]` presents mq-agent worker status without reading its store or changing jobs.

- `verifier-mq-hal`: shared Codex/Claude runtime-verification skill with isolated state, deterministic CLI probes and explicit fixture/live evidence boundaries.

### Fixed

- `.mq/repo-contract.json` declares `release_mode: pull_request`. `main` requires
  passing checks, for admins too, so the direct push that `direct` allowed would
  be rejected after the release commit and tag already existed locally.

## [2.7.0] - 2026-12-11

### Added

- `mq-hal follow-up [--json]`: read-only view of mq-agent's durable task
  follow-up as reported by `mq-agent follow-up status --json`: waiting tasks,
  the last observation, stop reasons and findings, report ids, delivery totals
  and the scheduler state. mq-hal never opens the follow-up store and changes
  no task. `mq.follow-up-status.v1` is declared under `compatibility.consumes`.
  Needs mq-agent v1.42.0 or later.
- `mq-hal outcomes [--json]`: read-only view of routing-outcome transfer drift
  as reported by `mq-agent route outcomes status --json`: the state, the write
  gate's counts and the last transfer record. mq-hal never reads either store
  and maps no states of its own. `mq.route-outcome-transfer-status.v1` is
  declared under `compatibility.consumes`.
- `mq-hal exports [--json]`: read-only view of mqobsidian's canonical export
  bundle as reported by `mq-agent obsidian exports status --json`: whether the
  consumer would accept it, why not, surface ages and the last refresh record.
  mq-hal never reads the vault and adds no threshold or state of its own.
  `mq.obsidian-export-status.v1` is declared under `compatibility.consumes`.

### Changed

- CI runs the HAL smoke tests on macOS Intel (#78).
- Shared Claude Code settings keep no machine-specific allow rules and no
  broad `python3 -c` rule; deny and ask rules were added (#76, #77).

## [2.6.1] - 2026-11-03

### Fixed

- CI and Brief now report local HEAD with the latest run per workflow/event; no runs is unknown.
- Complete repo-status-json command documentation and syntax gate; failed collectors always return a nonempty error.
- Ignore machine-specific Claude settings.
- `mq-hal repo-status-json --repo <name>` is now a real subcommand. It
  was only a prompt intent, so mq-mcp's `hal_repo_report` mode
  `repo-status-json`, which passes `--repo`, exited 2 with
  `unrecognized arguments`. An unknown repo now exits 2 instead of
  the intent's silent fallback to the default repo, and stdout is pure
  JSON. The prompt intent shares the same builder.
- `mq-hal release-brief` now fails the release check when the target tag
  already has a GitHub release, and says how many commits have landed
  since. It compared the target with the latest release and called a
  match OK, so a repo whose VERSION was already out read `ready` and was
  told to publish that tag again. "release not found" is OK; any other
  `gh` error stays a warning.
- `release-check.sh` now runs the Python unit tests in `tests/test_*.py`
  with pytest, one process per file. CI and the release gate never ran
  them before. CI installs pytest alongside jsonschema.

## [2.6.0] - 2026-10-24

### Added

- `mq-hal actions` shows a local, append-only ledger of what HAL ran,
  cancelled or refused. The router, `execute` steps and confirmed
  `open`/`fix` each write one `mq_hal.action.v1` entry to
  `$MQ_HAL_STATE_DIR/actions.jsonl` with intent, repo, routing, command,
  confirmation, outcome, exit code and duration (newest 1000 kept). Prompts
  and arguments are secret-redacted before write. A failed ledger write only
  warns; it never blocks the command.

- `audit --verification` and `stack-status --verification` present repo-signal's
  existing changed-file evidence as PASS, FAIL, STALE or NOT_VERIFIED, separately
  from structural/runtime status. Shared bounded read-only collection supports
  canonical and legacy stack views; missing or malformed evidence never passes.
  Default and sample paths do not start verification providers. No tests or
  receipt writes are performed by HAL.

- `mq-hal compatibility` shows the stack compatibility report produced by
  `mq-agent stack compatibility --json` (`mq.stack-compatibility.v1`):
  repositories, producer/consumer relationships, findings with every
  implicated repo, and mq-agent's next action. `--json` prints the producer's
  bytes. Transport differs from provenance in one way: mq-agent exits 2 for
  FAIL and 3 for UNAVAILABLE while still printing a report, so a non-zero exit
  with a valid report is a report, and the view passes mq-agent's exit code
  through. HAL derives no severity, blocking rule or remedy of its own.

- `mq-hal route readiness` and `mq-hal route divergence` expose mq-agent's
  evidence-gated learned-routing state as read-only operator views. HAL validates
  the producer schema IDs, preserves mq-agent's recommendation/status, current
  analysis era, route counts and safety flags, and never recomputes eligibility,
  ranks a route or grants promotion. Divergence defaults to mq-agent's current
  era and `docs-review`, with optional `--era` / `--task-class` filters.

- Consumer contracts for `mq-agent stack cockpit`, `release-check` and
  `provenance --json`: the schemas (and `runtime_identity`, which provenance
  references) are vendored in `schemas/vendor/`, and
  `tests/stack-contract-smoke.sh` checks them against mq-agent (CI checks out
  the four files), validates sanitized real-shaped fixtures, and feeds them
  through `hal.stack`, `hal.release` and `hal.provenance`. CI installs
  `jsonschema` for it.

- Consumer contract for `mqlaunch doctor --json` (`mq.doctor-status.v1`,
  owned by macos-scripts, vendored in `schemas/vendor/`).
  `tests/doctor-status-contract-smoke.sh` checks the copy against macos-scripts
  (CI checks it out), validates a fixture and `doctor-summary --sample`
  against the schema, and feeds the real shape through `brief` and
  `doctor_summary`.

- `mq-hal changes` compares the current check with the previous local
  snapshot and lists new, resolved, persisting, and unverified problems by
  stable check ID with source and timestamp. A check that is missing or
  `SKIPPED` after a previous problem is reported as unverified, never as
  resolved. Works without Ollama, supports `--json`, and reuses the dashboard
  collectors instead of adding new probes.

- `mq-hal feedback` is a read-only operator view over mq-agent Feedback
  Engine status, reports, comparisons and candidates. Machine JSON is passed
  through unchanged; human output renders producer verdicts and future unknown
  states neutrally without recomputing them. Mutating feedback actions remain
  outside HAL.

### Changed

- Default local Ollama model is `qwen3.5:9b` for every profile (router,
  planner, critic, code), the planner, routing, doctor and model checks,
  replacing `qwen3:4b-instruct`, `qwen3:8b` and `qwen2.5-coder:7b`. Install
  hints in README and guides pull `qwen3.5:9b`.

### Fixed

- Router `grep_repo` passes `.` to `rg`, so it no longer waits on stdin when
  stdin is not a terminal (pipes, scripts, CI).
- `mq-hal open --confirm` with a missing editor reports exit 127 instead of
  raising `FileNotFoundError`, and the attempt is recorded in the action ledger.
- Router output on a pipe: HAL's own line now comes before the command's
  output, and `mq-hal "..." | head` no longer ends with `BrokenPipeError`.
- `release-check.sh` no longer prints "all smoke tests passed" when a smoke
  test fails after an earlier gate has already failed.

- Stack verification resolves the cockpit label `mqlaunch` to the configured
  `macos-scripts` repo, preserving an explicit mqlaunch override. Register
  `mqobsidian` in the default repository map so both components are checked
  instead of reported as unconfigured.

- `hal.py`, `doctor_summary.py`, `fix_planner.py` and `model_test.py` send
  `think: false` to Ollama, as `planner.py` already did. qwen3.5 thinks by
  default: `model_test.py` took 25 s against its 30 s timeout, now 0.8 s, and
  an intent request took 46-80 s instead of 1.1 s.
- `hal/operator.py` is now `hal/operator_actions.py`. Run as a script it put
  `hal/` first on `sys.path` and shadowed the stdlib `operator` module, so on
  any Python that does not import `collections` at startup (a python.org
  build, or `python3 -S`) mq-hal crashed on import with a circular-import
  error. `tests/stdlib-shadow-smoke.sh` forbids stdlib names in `hal/` and
  `scripts/` and runs every `hal/` module without `site`.

- `mq-hal release` showed readiness `unknown` for every repo on real
  `mq-agent stack release-check` output: the parser looked for `ready` /
  `status` on each repo, and real items carry `blockers` and `warnings`
  lists instead. A repo with blockers is now `no`, one without is `yes`
  (warnings do not block).

- `doctor-summary` miscounted real doctor output: walking every string read
  the top-level `status` as a second warning and a check's `detail: missing`
  as a serious issue — 1 serious and 2 warnings for a run with 0 failures and
  1 warning. A `mq.doctor-status.v1` document is now read from its own summary
  and checks; other doctors keep the heuristic. The `--sample` document used a
  `message` key real output never had and is now shaped like v1.

- `mq-hal changes --no-save` no longer reports "baseline recorded" when there
  is no previous snapshot; it says the baseline was not saved.

- `mq-hal stack` reads the cockpit contract `mq-agent` actually emits. The view
  still expected `components[]` / `name` / `status` / `overall`, while
  `mq-agent stack cockpit --json` emits `repos[]` / `repo` / `gate` /
  `overall_gate` under `mq_stack_cockpit.v1`. Cockpit placeholder dashes are
  now read as absent rather than as operator statuses, and the shared feedback
  normalizer knows the cockpit vocabulary — `GO`, `NO-GO`, `REVIEW`, `DRIFT`,
  `BLOCKED`, `fresh`, `aging`, `stale`. The smoke case is copied from the real
  cockpit-v1 shape, so the test no longer agrees with an imaginary producer.
  No routing authority moves into `mq-hal`; this stays a presentation fix.

- `mq-hal brain` and `mq-hal runtime` find truth exports where `mq-agent` writes
  them. `mq-agent` writes stack truth under `memory/stack-truth/` while `mq-hal`
  probed only a top-level `truth/`, so `brain` reported zero truth exports and
  `runtime` warned `missing: truth` with the producer output sitting there.
  Accepted locations are centralized in `BRAIN_FOLDER_SOURCES` and both commands
  read the same mapping. Freshness and aging remain a separate concern; no
  scheduler was added.

- Two module invariants that the rebuilt ports had reintroduced: `hal/stack.py`
  regained a shebang despite having no `__main__` and never being executed
  directly, and the script-mode fallback imports in `hal/brain.py` and
  `hal/runtime.py` lost their explicit `type: ignore[no-redef,
  import-not-found]` annotations. Behaviour is unchanged.

## [2.5.0] - 2026-09-10

Explicit Cloud Code Planning adds the first deliberately cloud-backed
mq-hal command without changing the local meaning of existing commands.

### Added

- `mq-hal code-plan --provider openai --repo <repo> "<goal>"`.
- Explicit provider boundary in `hal/provider.py`.
- Versioned and validated plan-schema handling for provider responses.
- Metadata-only cloud-egress notice before network I/O.
- Provider boundary and code-plan smoke coverage.

### Changed

- OpenAI strict JSON-schema requirements are derived at the request
  boundary without modifying the local `PLAN_SCHEMA`.
- Release checks now detect a previously declared version that was
  tagged but never published.
- Release smoke tests no longer invoke interactive command surfaces
  with inherited stdin.

### Security

- Existing `mq-hal plan`, `critic`, routing and model configuration
  cannot silently switch to cloud execution.
- Cloud execution requires explicit command-level operator intent.
- Missing credentials fail before egress.
- Provider, transport, response and schema failures remain distinct.
- No implicit provider fallback is permitted.

## [2.4.0] - 2026-09-09

Runtime Provenance Presentation shows which code the MQ stack is actually
running. `mq-agent` owns `mq.stack-provenance.v1` — the observations, the
comparisons, the reason codes, the status and the remediation. `mq-hal` shows
the record it is given and concludes nothing from it.

### Added

- `mq-hal provenance` renders the runtime provenance record produced by
  `mq-agent stack provenance --json`, and `mq-hal provenance --json` prints the
  producer's own bytes unchanged.
- `hal/provenance.py` carries the record and its transport failures. A missing
  binary, a timeout, a non-zero exit, unparseable output, an unexpected shape,
  or a document that is not `mq.stack-provenance.v1` all yield no record — never
  a synthesized finding.
- `hal/provenance_view.py` presents the record. Colour keys on the supplied
  status only, so an unfamiliar future status or reason code from `mq-agent`
  reaches the screen verbatim instead of being crashed on, dropped, or
  translated into vocabulary `mq-hal` already knows.
- `.mq/repo-contract.json` declares `mq.stack-provenance.v1` under
  `compatibility.consumes` — the first consumption edge `mq-hal` declares.
- Transport and presentation smoke coverage, including the seven ways
  transport can fail to obtain a record, the four kinds of absence that must
  not collapse, and AST invariants holding the two modules to opposite rules.

### Changed

- Exit codes separate transport from verdict: any obtained record exits 0
  whatever its status, and only a failure to obtain one exits non-zero.
  `mq-hal provenance` is a view, not a gate.
- ROADMAP records v2.4.0 as complete and `docs/INTEGRATION.md` carries the
  durable rule that reason codes, comparisons, status and remediation stay with
  `mq-agent`.

## [2.3.0] - 2026-08-23

Local-First Model Routing Control Room makes mq-agent's advisory local-model
routing decisions, verified outcomes, and escalation reasons visible in HAL
without transferring routing or history ownership to mq-hal.

### Added

- `mq-hal route`, `route status`, `route inspect`, `route history`,
  `route accuracy`, and `route explain` as a read-only operator surface over
  versioned mq-agent routing contracts.
- A Model Routing panel in the operator dashboard, including degraded WARN
  behavior when mq-agent or Ollama is unavailable.
- Closed JSON status schema, command-surface documentation, and positive and
  negative routing smoke coverage.

### Changed

- The v2.3.0 evidence review is closed as `NOT_ELIGIBLE`: automatic local
  routing remains disabled and `diff-summary` remains in shadow mode because
  the configured local model did not meet the verification-success gate.
- ROADMAP now marks the cross-repository routing initiative complete while
  preserving mq-agent as policy authority and mqobsidian as durable-history
  owner.

## [2.2.0] - 2026-08-03

Operator Feedback Polish makes interactive input and confirmed action outcomes
visible without changing mq-hal's routing or ownership boundaries.

### Added

- `mq.feedback.v1` and `schemas/feedback.schema.json` standardize status,
  explanations, evidence, and advisory `next_action` metadata across the main
  operator surfaces.
- Dashboard feedback for refresh, back navigation, invalid choices, and exit.
- Explicit `DONE` and `ERROR` results after confirmed `open` and `fix` actions,
  preserving non-zero editor and mqlaunch exit codes.

### Changed

- Main operator statuses now normalize to `PASS`, `WARN`, `FAIL`, `SKIPPED`,
  or `UNAVAILABLE`; degraded dependencies include a read-only next command.
- Operator previews expose command, repo/owner, safety class, expected effect,
  cancellation guidance, and delegated exit status.
- `release-check.sh` now conforms to the `repo_release_check.v1` contract: `--json` emits the machine-readable object (`schema`, `repo`, `status`, `blockers`, `warnings`, `evidence`) on stdout and exits 0; `--json` and `--dry-run` run read-only and network-free. Human mode is unchanged. This lets mq-agent's `stack release --all --preflight` read mq-hal's release verdict.

## [2.1.1] - 2026-07-16

### Added

- `mq-hal history` renders approved mq-agent stack-loop audit attempts from
  `stack-loop-history.jsonl` and ignores malformed or unknown schema records.
- Release metadata refreshed for the current mq-hal branch work.

### Changed

- Updated version metadata to reflect the latest mq-hal release state.

## [2.1.0] - 2026-06-17

Context Pack Status — mq-hal gains read-only visibility into the mqobsidian
token-reduction layer. mq-hal observes the context scaffold and latest task
pack; it never generates packs (that stays in `mq-agent`) and never writes to
mqobsidian (durable schemas/templates stay there).

### Added

- `mq-hal context` — read-only Context Pack Status for the mqobsidian
  token-reduction layer, with `status`, `latest-pack`, `budget`, and `open`
  subcommands plus `--json`, `--sample`, `--root`, and `--no-budget`. It checks
  the context scaffold (`docs/context-budget.md`,
  `docs/roadmap-token-reduction.md`, `schemas/context-pack.v1.json`,
  `templates/context-pack.md`, `examples/sanitized-context-pack.md`,
  `scripts/check-token-budget.py`) and the latest task pack at
  `.mq/context/task-pack.md`. `budget` delegates to mqobsidian's
  `check-token-budget.py`; missing mqobsidian reports `WARN`, never `FAIL`.
  mq-hal only shows status — context-pack generation stays in `mq-agent` and
  durable schemas/templates stay in `mqobsidian`.
- Added `hal/context.py`, `tests/context-smoke.sh`, and a `Context` panel
  (section 6) in the operator dashboard.

## [2.0.0] - 2026-06-13

HAL Operator Platform — the capstone of the v1.3–v1.9 operator build. Running
`mq-hal` with no arguments opens one operator dashboard that reads the whole MQ
stack (stack health, brain/memory, release readiness, local runtime, history,
and alerts) without opening a single repo. mq-hal stays read-only: it observes,
summarizes, displays, and routes — it never thinks, reviews, or stores.

### Added

- `mq-hal stack` / `mq-hal status` now read the operator stack view from
  `mq-agent stack cockpit --json` when available.
- Added `hal/stack.py`, `hal/status.py`, and `hal/doctor.py` as the v1.3
  operator foundation modules.
- `mq-hal brain` control center with `health`, `recent`, and `search`
  subcommands for read-only mqobsidian/HAL memory visibility.
- Added `tests/brain-smoke.sh` coverage for brain summary, health, recent,
  search, JSON, and sample output.
- `mq-hal release` control center with `gates` and `blockers` subcommands
  backed by `mq-agent stack release-check --json`.
- Added `tests/release-control-smoke.sh` coverage for release summary, gates,
  blockers, JSON, sample output, and `release-brief` compatibility.
- `mq-hal brain open` and `mq-hal brain sync-status` bridge to the Obsidian CLI
  for note reads and confirmed `status` property updates.
- `mq-hal brain ingest-url` captures clean Markdown from web pages through
  Defuddle and writes confirmed captures into the Obsidian vault.
- `mq-hal runtime` and `mq-hal runtime services` show read-only Runtime Control
  for Ollama, mq-mcp, GitHub, and brain health with `RUNNING`, `WARN`, and
  `DOWN` statuses.
- `mq-hal` without arguments now opens the read-only operator dashboard, with
  `mq-hal dashboard` available as an explicit command.
- `mq-hal history` and `mq-hal alerts` add the v1.8 Timeline & History layer
  for stack score, brain growth, release history, and current dashboard alerts.
- `mq-hal next`, `mq-hal fix`, and `mq-hal open` add v1.9 Operator Actions for
  routing blockers to existing local tools.

### Changed

- `stack-status` keeps the legacy local collector behind `--legacy` and as a
  text fallback when mq-agent cockpit data is unavailable.
- Documentation now describes `mq-hal stack`, `mq-hal status`, and the
  mq-agent cockpit input boundary.
- ROADMAP now marks v1.4.0 Brain Control Center done and points the next step
  at v1.5.0 Release Control Center.
- ROADMAP now marks v1.5.0 Release Control Center done and points the next
  step at v1.6.0 Runtime Control.
- ROADMAP now marks v1.6.0 Runtime Control done and points the next step at
  v1.7.0 TUI Dashboard.
- ROADMAP now marks v1.7.0 TUI Dashboard done and points the next step at
  v1.8.0 Timeline & History.
- ROADMAP now marks v1.8.0 Timeline & History done and points the next step at
  v1.9.0 Operator Actions.
- ROADMAP now marks v1.9.0 Operator Actions done and points the next step at
  v2.0.0 HAL Operator Platform.

---

## [1.2.0] - 2026-06-01

### Added

- `stack-status` vector-store health probe — `_probe_vector_item_count()` tries
  `POST localhost:8765/tools/list_semantic_memory` (2 s timeout, never raises).
  Returns item count or `None` when unavailable.
- `_probe_mq_mcp_http()` extended with two new fields:
  - `has_vector_store_tools` — `search_semantic_memory` or `list_semantic_memory` present
  - `vector_item_count` — item count from `list_semantic_memory`, or `None`
- `collect_mq_mcp()` — when mq-mcp HTTP is reachable, `vector` field is now
  derived from HTTP probe (`ok` / `no-vector-tools`) instead of file existence check
- `collect_mq_mcp()` — two new output fields: `has_vector_store_tools`, `vector_item_count`
- `stack-status` render — new `vector_store=ok items=N` line shown when mq-mcp is reachable

### Changed

- SAMPLE — updated to include `has_vector_store_tools: true`, `vector_item_count: 42`
- ROADMAP — v1.2.0 marked Done; current status updated
- README badge — v1.1.0 → v1.2.0
- `stack-status-smoke.sh` — added assertions for `vector_store=`, `has_vector_store_tools`,
  `vector_item_count` in sample output

---

## [1.1.0] - 2026-06-01

### Added

- `stack-status` mq-mcp HTTP health probe — `_probe_mq_mcp_http()` tries
  `GET localhost:8765/tools` (2 s timeout, never raises). Reports:
  - `http_reachable` — whether mq-mcp server is running
  - `tool_count` — number of registered tools
  - `has_orchestration_contract` — `validate_orchestration_contract` present
  - `has_learn_tools` — `learn_status` / `search_learned_patterns` present
  - `has_review_skills` — `list_review_skills` / `review_file` present
- `stack-status` render — new `http=` line shows reachability and feature flags
- `stack-status` recommendation — suggests `mq-agent mcp start` when mq-mcp
  is installed but not reachable

### Changed

- ROADMAP — `Current status` updated to v1.0.3; v1.0.3 marked Done;
  v1.1.0 added to release map
- README badge — v1.0.3 → v1.1.0
- SAMPLE — updated to include the five new `http_*` / feature-flag fields

## [1.0.3] - 2026-05-31

### Changed

- ROADMAP: ticked off 9 stale open items — intent risk classification,
  rollback-plan and requires-confirmation fields (all implemented in
  v0.14.0), GitHub Actions gate, and observability items covered by
  `env-status`. Only two explicitly deferred items remain, both requiring
  external infrastructure (mq-mcp, vector store).
- ROADMAP: `Current status` updated to v1.0.3; v1.0.3 added to release map.

## [1.0.2] - 2026-05-31

### Added

- `mq-hal env-status` (`env`) — HAL environment variable report, tool
  availability check, and degraded-mode recommendations. Shows which of
  `OLLAMA_URL`, `OLLAMA_MODEL`, `MQ_HAL_STATE_DIR`, `EDITOR`, and related
  vars are set vs default. Reports availability of git, Python, Ollama,
  ripgrep, gh, mqlaunch, repo-signal, mq-agent and mq-image-analyze.
  Prints actionable fix hints for missing optional tools.
- `tests/env-status-smoke.sh` — 6-step smoke test.

### Changed

- ROADMAP: `Current status` updated to v1.0.2; model-status and stack-status
  ticked off in observability layer; v1.0.1 and v1.0.2 added to release map.
- `docs/COMMAND_SURFACE.md` — `env-status` added (35 commands total).
- `release-check.sh` — `env_status.py` syntax check and `env-status-smoke.sh`
  added to smoke suite.

## [1.0.1] - 2026-05-31

### Added

- `mq-hal learn` — local lesson store for verified learnings from Codex,
  Claude, or manual work. Subcommands: `add`, `list`, `show <id>`,
  `search <query>`, `summarize`. Storage: `~/.mq-hal/learn/lessons.jsonl`.
- Secret redaction before write: `api_key:`, `token:`, `bearer`, `ghp_*`,
  `sk-*` patterns are replaced with `[REDACTED]`.
- `docs/LEARNING.md` — learn layer documentation with storage format,
  safety rules, and distinction from session memory.
- `tests/learn-smoke.sh` — 8-step smoke test covering add, list, show,
  search, summarize, redaction, and JSON output. Wired into CI and
  `release-check.sh`.

### Changed

- `docs/COMMAND_SURFACE.md` — `learn` added to named command table
  (34 commands total, Memory=Yes).
- `release-check.sh` — `learn.py` syntax check and `learn-smoke.sh`
  added to smoke test suite.

## [1.0.0] - 2026-05-31

### Added

- `docs/FORMATS.md` — declares stable on-disk formats for repo config
  (`config/repos.json`), session memory (`~/.mq-hal/session.jsonl`) and
  timeline output.
- `docs/TROUBLESHOOTING.md` — common problems and fixes for install, config,
  Ollama, model profiles, release-check, smoke tests and session memory.

### Changed

- ROADMAP v1.0.0 requirements fully satisfied: all 19 items done.
- Release map updated: v0.15.x marked done, v1.0.0 promoted to current.
- README version badge updated to blue (stable release).
- GitHub Pages subtitle updated to "stable local HAL command router".

### Security

- Full safety audit: no `shell=True`, no `os.system`, intent output
  normalized before routing, path escape protection (`is_within()`),
  executor `validate_command` + critic gate + dry-run default. No
  critical safety gaps found.

## [0.15.2] - 2026-05-31

### Changed

- `release-check.sh` now checks whether the GitHub release tag for the current
  version already exists; fails if it does, preventing accidental re-release.
- `release-check.sh` smoke tests use `|| fail "..."` so all failures are
  collected and reported together with the FAILED banner, instead of exiting
  silently at the first failure.
- `tools/check-command-docs.sh` extracts commands dynamically from the case
  statement in `bin/mq-hal` instead of a hardcoded list, blocking release if
  any dispatched command is undocumented in `docs/COMMAND_SURFACE.md`.
- ROADMAP release gate v2 items marked complete.

## [0.15.1] - 2026-05-31

### Fixed

- `tests/repo-memory-smoke.sh` now points repo-memory at the active checkout
  via `MQ_HAL_CONFIG_PATH`, so GitHub Actions does not depend on `~/mq-hal`
  existing on the runner.
- `scripts/repo_memory.py` supports `MQ_HAL_CONFIG_PATH` for deterministic
  test and CI configuration overrides.

## [0.15.0] - 2026-05-31

### Added

- Visual HAL: `mq-hal analyze-diagram`, `mq-hal review-ui`, and
  `mq-hal architecture-brief` for read-only diagram/UI observations,
  trust-boundary prompts, and draft YAML output.
- `scripts/visual_hal.py` with deterministic local fallback and optional
  read-only `mq-image-analyze` context when available.
- Install/update flow: `install.sh`, `uninstall.sh`, `upgrade.sh`,
  `mq-hal version`, `mq-hal config-check`, and `mq-hal update`.
- `docs/INSTALL.md` with PATH setup, shell completion notes, clean reinstall
  steps, uninstall behavior, and an optional Homebrew formula plan.
- `release-check.sh --dry-run` for non-mutating release validation.
- `tests/visual-hal-smoke.sh` and `tests/install-flow-smoke.sh`, wired into
  CI, `tests/smoke.sh`, and `release-check.sh`.

### Changed

- Command registry, command surface docs, README proof list, and roadmap now
  include Visual HAL and install/update commands.

## [0.14.2] - 2026-05-31

### Added

- `scripts/executor.py` — `mq-hal execute plan.json --confirm`: executes a
  validated plan step by step after a pre-flight critic check. Without
  `--confirm`, it prints a dry-run preview.
- `execute` refuses critic `FAIL` plans, rejects shell operators in
  `safe_command`, and asks again for steps marked `requires_confirm`.
- `tests/execute-smoke.sh` — 5 checks covering dry-run preview, confirmed
  safe execution, dangerous-plan refusal, and shell-operator refusal.
- `scripts/model_profiles.py` plus `--model <profile>` for the router and
  planner, backed by `config/models.json`.
- `scripts/model_status.py` — `mq-hal model-status`: read-only Ollama
  reachability, latency, and configured profile availability check.
- `scripts/model_test.py` — `mq-hal model-test`: read-only structured
  generation smoke check for a selected model profile.
- Prompt regression smoke tests for deterministic routing.
- `scripts/repo_memory.py` — `mq-hal index/search/ask-repo/repo-map`:
  local deterministic repo memory with optional Ollama embeddings.
- `scripts/critic.py` — `mq-hal critic plan.json`: deterministic safety
  review of a saved plan with 8 checks: rollback, validation, confirmation
  flags, dangerous commands, known repos, scope (file count), step count,
  and missing tests. Verdict: PASS / REVIEW / FAIL.
- Reads from file path, stdin (`-`), or `--sample`. Returns exit 1 on FAIL.
- `tests/critic-smoke.sh` — 6 checks including dangerous plan → FAIL and
  clean plan → PASS/REVIEW assertions.

## [0.14.1] - 2026-05-30

### Added

- `scripts/planner.py` — `mq-hal plan "<goal>"`: generates a structured
  local plan via Ollama with goal, affected repos/files, risk level,
  numbered steps with safe_command and requires_confirm, validation
  checklist, and rollback_plan.
- `prompts/planner.txt` — dedicated planning system prompt with risk
  level definitions and safety rules.
- `--out <file>` flag saves the plan to a JSON file for use with
  `mq-hal critic` (future).
- `--no-ai` returns a stub plan; Ollama fallback on unavailability.
- `tests/plan-smoke.sh` — 6 checks: syntax, sample output, section
  headings, JSON shape, --out file save, --no-ai stub plan.

## [0.14.0] - 2026-05-30

### Added

- `config/tools.json` — machine-readable tool registry: 16 named
  commands with risk_level, requires_confirm, uses_ai, writes_memory,
  and mqlaunch_alias.
- `scripts/tools_list.py` — `mq-hal tools` and `mq-hal tools --json`:
  list available HAL tools from the registry.
- `config/models.json` — model profile registry: router, planner,
  critic, code profiles with model name and reasoning_effort.
- `scripts/models_list.py` — `mq-hal models` and `mq-hal models --json`:
  show available model profiles.
- Intent schema carry-forward (from v0.11.0): `risk_level`,
  `rollback_plan`, `requires_confirmation` added as optional nullable
  fields to `schemas/intent.schema.json` and `INTENT_SCHEMA` in
  `hal.py`. `parse_intent` and `empty_intent` updated accordingly.
- Session summaries: `mq-hal session` now shows a type-count summary
  at the bottom of the event list.
- `tests/tools-smoke.sh` and `tests/models-smoke.sh` (4 checks each).
- All new smoke tests wired into `tests/smoke.sh`, `release-check.sh`,
  and `.github/workflows/tests.yml`.

### Fixed

- `handle_intent` in `hal.py`: move `refuse` and mqlaunch allowlist
  rejection before `resolve_repo`/`ensure_repo_exists` — fixes CI
  failure on GitHub Actions where configured repos do not exist on the
  runner.
- `tests/router-safety-smoke.sh`: replace CLI-level `--confirm` test
  (which needed a real repo path) with a Python-level test using
  `confirm_command` and `run_planned_command` directly.

## [0.13.0] - 2026-05-30

### Added

- `scripts/hello.py` — `mq-hal hello` / `mq-hal status-screen`: greeting
  and quick status screen showing active repo, version, memory brief, and
  recent session events.
- `timeline --compact` flag: short format showing only time, type, and
  repo — no status column, useful for at-a-glance overviews.
- `docs/BRIDGET.md` — Bridget/HAL identity doc: roles, architecture,
  design rules, and identity background.
- `docs/VOICE_MODE.md` — voice mode design doc: principles, non-goals,
  proposed local TTS/STT pipeline, Bridget voice toggle design, and
  safety constraints.
- `tests/hello-smoke.sh` — 5-check smoke test covering syntax, sample
  output, section headings, JSON shape, and status-screen alias.
- `hello` added to `docs/COMMAND_SURFACE.md` and
  `tools/check-command-docs.sh`.
- Both new tests wired into `tests/smoke.sh` and `release-check.sh`.

## [0.12.0] - 2026-05-29

### Added

- `scripts/memory_status.py` — `mq-hal memory-status` and
  `mq-hal memory-brief`: show mq-agent semantic memory state with graceful
  fallback if mq-agent is not installed. Checks `$MQ_AGENT_BIN`, PATH,
  and known local paths.
- `scripts/agent_brief.py` — `mq-hal agent-brief`: mq-agent availability
  and memory summary in one command.
- mq-agent added to `mq-hal stack-status` tools table.
- Memory brief line added to `mq-hal brief` and `mq-hal release-brief`
  output.
- `tests/memory-status-smoke.sh` and `tests/agent-brief-smoke.sh` —
  smoke tests covering sample output, JSON shape, brief format, and
  fallback when mq-agent is absent.
- Both new smoke tests wired into `tests/smoke.sh` and `release-check.sh`.
- `memory-status`, `memory-brief`, and `agent-brief` added to
  `docs/COMMAND_SURFACE.md` and `tools/check-command-docs.sh`.

## [0.11.0] - 2026-05-29

### Added

- `schemas/intent.schema.json` — formal JSON Schema for the mq-hal intent
  contract, extracted from the inline dict in `scripts/hal.py`.
- `docs/INTENT_CONTRACT.md` — complete contract covering all 15 intent
  types, field reference, rejection behavior table, no-AI deterministic
  fallback patterns, and valid/rejected examples.
- `docs/COMMAND_SURFACE.md` — compact canonical command registry: 13
  named commands with AI/memory/confirm flags and mqlaunch aliases, plus
  the full router intent allowlist with safety classes.
- `tests/intent-schema-smoke.sh` — 7-check smoke test verifying schema
  file integrity, schema/code enum parity, unknown intent → refuse,
  malformed JSON → refuse, path escape rejection, and branch name
  validation.
- `tests/router-safety-smoke.sh` — 6-check smoke test verifying handler
  coverage via AST analysis, refuse exit 2, unknown mqlaunch exit 2,
  `--confirm` cancel exit 130, empty prompt help, and mqlaunch allowlist
  structure.
- `tools/check-command-docs.sh` — fails if any canonical command is
  missing from `docs/COMMAND_SURFACE.md` or `bin/mq-hal` dispatch.
- Intent contract verification step in `release-check.sh`: checks file
  presence and validates schema const and enum match `hal.py` at release
  time.
- Intent contract smoke tests and command surface check added to
  `tests/smoke.sh` and `release-check.sh`.

## [0.10.1] - 2026-05-23

### Fixed

- Fixed `docs/index.html` Pages version badge from v0.9.1 to v0.10.1 (was two releases behind).
- Added `tests/hal-router-smoke.sh` to CI workflow — it existed but was never run in CI.

### Added

- `release-check.sh` — pre-release gate covering Python syntax check for all scripts, README markdown guard, version sync across README/CHANGELOG/docs/index.html, and all 13 smoke tests.
- `Proof` section in README listing what is verified: JSON-only model output, router allowlist enforcement, fix planner no-execute guarantee, local session memory, and smoke test coverage.
- `docs-smoke.sh` now checks that `docs/index.html` version matches `VERSION` file.
- `tools/markdown_guard.py` now requires `## Proof` section in README.

## [0.10.0] - 2026-05-20

### Added

- Added `mq-hal stack-status` for a read-only local stack overview.
- Shows `mq-hal`, `mqlaunch`, `repo-signal`, optional `bridget`, configured repos, git state, VERSION, and repo-signal publish status.
- Added `tests/stack-status-smoke.sh`.
- Documented Stack Status in README and command surface docs.

## [0.9.2] - 2026-05-19

### Fixed

- Added `tools/write_readme.py` to regenerate README with clean fenced code blocks.
- Added `tools/markdown_guard.py` to prevent flattened README rendering regressions.
- Strengthened docs smoke coverage to run the README markdown guard.
- Regenerated README for the v0.9.x HAL command surface.

<!-- markdownlint-disable MD024 -->

## [0.9.1] - 2026-05-17

### Fixed

- Fixed `release-brief` opening ChatGPT browser tabs when called via `mq-hal`. The `run()` helper in `release_brief.py` now passes `stdin=subprocess.DEVNULL` so subprocesses cannot block on terminal input or trigger `pause_enter` reads.
- Synced `docs/index.html` version badge from v0.9.0 to v0.9.1.
- Strengthened `docs-smoke.sh` from 12 to 15 checks: command surface file existence, README links to command surface, and clean fence info string validation.

## [0.9.0] - 2026-05-17

### Added

- Added `mq-hal audit` — publish quality and README quality audit via `repo-signal`.
- Runs `repo-signal publish-checklist` and `repo-signal readme-score`, derives overall status (`ready` / `needs_review` / `not_ready`).
- Supports `--json`, `--sample`, `--repo`, `--no-memory`.
- Added `tests/audit-smoke.sh` (4 checks).
- Extended `docs-smoke.sh` to 12 checks including Audit coverage.
- Documented HAL Audit in README.

## [0.8.1] - 2026-05-17

### Fixed

- Stabilized GitHub Actions workflow for the v0.8.x command set.
- Added `--sample` flag to `brief.py` so smoke tests run without requiring a live repo.
- Hardened `release-brief-smoke.sh` to 5 checks including `release` alias routing.
- Strengthened `docs-smoke.sh` to 11 checks including Release Brief coverage.

## [0.8.0] - 2026-05-17

### Added

- Added `mq-hal release-brief` for read-only release readiness summaries.
- Checks VERSION, CHANGELOG, README version reference, git state, CI status, latest release, doctor summary, and release-check.
- Supports `--json`, `--sample`, `--skip-gh`, `--skip-doctor`, `--skip-release-check`, `--no-memory`.
- Added `tests/release-brief-smoke.sh` and CI workflow coverage.
- Added `brief-smoke.sh` to CI workflow (was missing).

## [0.7.1] - 2026-05-17

### Fixed

- Regenerated README with balanced fenced code blocks for clean GitHub rendering.
- Added HAL Repo Ops section to README documenting `repo-status` and `ci`.
- Strengthened docs smoke test to 10 checks including Repo Ops coverage.
- Synced GitHub Pages with v0.7.1 command set.

## [0.7.0] - 2026-05-17

### Added

- Added `mq-hal repo-status` — read-only git repo status with branch, dirty state, recent commits, and tags.
- Added `mq-hal ci` — read-only GitHub Actions status via `gh run list`.
- Both commands support `--json`, `--sample`, and `--repo` flags.
- Added `tests/repo-status-smoke.sh` and `tests/ci-status-smoke.sh`.
- Added CI syntax and smoke coverage for both new scripts.

## [0.6.0] - 2026-05-17

### Added

- Added `mq-hal brief` — quick status snapshot combining git, doctor, CI, release, and last session note.
- Added `mqlaunch hal brief` bridge command.
- Updated HAL menu with Observe / Plan / Memory / Debug sections; Brief is now item 1.
- Added `tests/brief-smoke.sh`.

## [0.5.2] - 2026-05-17

### Fixed

- Rewrote README using generated fenced code blocks to fix GitHub rendering.
- Strengthened docs smoke test to check balanced markdown fences and multiline helper examples.

<!-- markdownlint-disable MD024 -->

All notable changes to mq-hal are documented here.

## [0.5.1] – 2026-05-16

### Added

- Added `docs/INTEGRATION.md` — HAL Integration Contract covering architecture, feature contract, bridge contract, tool policy, safety rules, memory policy, and versioning strategy.
- Added `tests/docs-smoke.sh` — verifies README, integration contract, and key structural markers.
- Added docs smoke test to CI.

### Fixed

- Rewrote README with consistent `---` separators so GitHub renders all code blocks correctly.

## [0.5.0] – 2026-05-16

### Added

- Added `mq-hal timeline` — compact terminal table view over HAL Session Memory.
- Added `--details` flag to show one-line summary under each timeline row.
- Added `--repo`, `--type`, `--limit`, and `--json` filters for timeline.
- Added `tests/timeline-smoke.sh` and CI coverage for `timeline.py`.

### Fixed

- Rewrote README markdown for clean GitHub rendering — each code block separated by blank lines.

## [0.4.0] – 2026-05-16

### Added

- Added HAL Session Memory backed by local JSONL storage in `~/.mq-hal/session.jsonl`.
- Added `mq-hal session`, `mq-hal last`, `mq-hal remember`, and `mq-hal memory-path` commands.
- Added automatic memory capture for `doctor-summary` and `fix-doctor` results.
- Added `--no-memory` flag to `doctor-summary` and `fix-doctor` to suppress memory writes.
- Added `MQ_HAL_DISABLE_MEMORY=1` environment variable to disable memory globally.
- Added `tests/session-memory-smoke.sh` and CI coverage for `session_memory.py`.
- Fixed double-save: `fix-doctor` subprocess call to `doctor_summary.py` now uses `--no-memory`.

## [0.3.1] – 2026-05-16

### Fixed

- Fixed CI failure in `fix-planner-smoke.sh` — added `--sample` flag to `fix_planner.py` so smoke tests run against embedded sample data instead of requiring a live `macos-scripts` repo on the runner.

## [0.3.0] – 2026-05-16

### Added

- Added `mq-hal fix-doctor` for safe fix planning from HAL Doctor Summary.
- Added command sanitization — blocks destructive tokens, allowlist-filters suggestions.
- Added `prompts/fix-planner.txt` system prompt for the planner model.
- Added `tests/fix-planner-smoke.sh` with syntax, JSON, and text output checks.
- Updated CI to cover `fix_planner.py` syntax and fix-planner smoke test.

## [0.2.0] – 2026-05-16

### Added

- Added `mq-hal doctor-summary` — runs `mqlaunch doctor --json`, parses the output, and summarizes health status with Ollama.
- Added deterministic fallback summary when Ollama is unavailable (`--no-ai`).
- Added `--json` output mode for machine-readable summary.
- Added `--sample` flag for smoke testing without a live repo.
- Added `prompts/doctor-summary.txt` system prompt for the summary model.
- Added `tests/doctor-summary-smoke.sh` with syntax, text, and JSON checks.
- Updated CI to cover `doctor_summary.py` syntax and smoke test.

## [0.1.0] – 2026-05-16

### Added

- Natural language command routing via Ollama (qwen3:4b-instruct)
- Structured JSON intent schema with allowlist enforcement
- Safe intent set: `help`, `list_repos`, `switch_repo`, `print_cd`, `pwd`, `repo_tree`, `git_status`, `git_log`, `run_mqlaunch`, `refuse`
- `mqlaunch` command allowlist: `doctor`, `release-check`, `selftest`, `perf`, `system-check`, `demo`
- Persistent active-repo state in `~/.mq-hal/state.json`
- `--cd` flag for shell `cd` integration (`mqhcd` zsh helper)
- `--list-repos` flag
- `--raw-intent` flag for debugging model output
- `OLLAMA_URL` and `OLLAMA_MODEL` environment variable overrides
- Symlink-safe bin wrapper via `python3 os.path.realpath`
