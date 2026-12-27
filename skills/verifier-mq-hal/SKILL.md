---
name: verifier-mq-hal
description: Verify an mq-hal change by running this checkout's CLI, inspecting intents, reports and failure paths, with temporary local state and no AI calls. Use when asked whether a HAL router, JSON output, dashboard or operator-view change really works. Not for running test suites, release gates or a whole-stack health check.
---

# Verify mq-hal runtime

Run the changed user-facing command and read its actual output. Report findings;
fix them only when the task includes fixing. Tests and static inspection do not
replace runtime evidence.

## Evals

### Should trigger

- "verify that the new HAL intent really routes correctly"
- "check this mq-hal JSON change before committing"
- "does the HAL dashboard still work at a narrow terminal width?"

### Should not trigger

- "run the mq-hal smoke tests" — follow the repo's test instructions
- "MQ stack status" — use the stack's status workflow
- "add a HAL intent" — use `hal-router-safety-maintainer`
- "make the HAL output prettier" — use `terminal-ui-polisher`

## Find the changed surface

Read the current repo instructions, then run from the mq-hal root:

```bash
git status -sb
git log --oneline origin/main..HEAD
git diff origin/main --stat
```

Include untracked files when identifying the change. Follow the implementation
through `bin/mq-hal` to the relevant CLI command. Do not import and call an
internal function as the verification. For documentation-only changes with no
runtime claim, report SKIP. If checking an already merged fix, name the commit
or comparison explicitly rather than treating an empty diff as a failure.

## Isolate state and run this checkout

Use `./bin/mq-hal`, not a potentially different installation on PATH. Even a
read-only routed command writes prompt history and an action ledger. Keep those
writes away from the operator's state:

```bash
VERIFY_DIR="$(mktemp -d)"
export MQ_HAL_STATE_DIR="$VERIFY_DIR/state"
export PYTHONDONTWRITEBYTECODE=1
./bin/mq-hal --help
```

Keep the real HOME: the repo allowlist in `config/repos.json` uses home-relative
paths. Do not edit that config to make a probe pass. If a configured repo or a
delegated tool is absent, name the missing dependency and report BLOCKED for
that path. Other probes can continue.

Use `--no-ai` on natural-language router calls. Without it the router can call
Ollama. Direct subcommands have their own options: check their help rather than
assuming a global flag applies to them.

For a router change, these are harmless baseline probes:

```bash
./bin/mq-hal --no-ai --raw-intent "show git status in mq-hal" > "$VERIFY_DIR/intent.json" 2> "$VERIFY_DIR/intent.err"
python3 -m json.tool "$VERIFY_DIR/intent.json"
./bin/mq-hal --no-ai "show git status in mq-hal"
```

The first command must emit JSON naming intent git_status and repo mq-hal;
it proves routing, not execution. The second must show this checkout's actual
Git status and records its action only under the temporary state directory.
Repeat the routed read to exercise an existing state file.

For a report change, run the exact changed subcommand, with --json if supported.
Save stdout, stderr and the exit code separately; parse stdout as JSON and check
the documented fields. A zero exit code alone is not proof of healthy contents.
If using --sample, label it fixture evidence: it proves rendering and parsing,
not that mq-agent, mq-mcp, repo-signal or GitHub is reachable.

## Probe a neighbouring failure

Choose at least one failure relevant to the change, for example:

```bash
./bin/mq-hal --no-ai --raw-intent "mq_verify_unroutable"
./bin/mq-hal --cd __mq_verify_missing_repo__
./bin/mq-hal repo-status-json --definitely-unknown
```

These must fail visibly with non-zero exit status. Capture stderr, too. Do not
let a pipe hide the HAL exit code. For state-loading changes, use a separate
temporary state directory with an old or damaged file; never damage real state.

For an interactive dashboard change, use a private tmux server and run
`./bin/mq-hal dashboard --sample` there first. Capture the changed screen and
probe a narrow size. Use env -u NO_COLOR and TERM=xterm-256color for a colour
comparison; agent shells may inherit NO_COLOR=1. Use NO_COLOR=1 for the
monochrome comparison. Stop only the tmux server this verification created.
If socket access is denied, request the needed execution permission; do not
replace the screen check with direct function calls. If denied, report BLOCKED.

## Boundaries and evidence

Do not invoke write-capable paths merely to verify a read-only change. Creating
branches, updating repos, executing plans, remembering notes, model tests,
cloud planning and service operations require their own task authorization.
The skill itself grants none. Inspect `docs/hal-command-surface.md` and the
changed handler before running any unfamiliar command.

For a before/after comparison, extract the named base commit into a temporary
directory with git archive, and use identical inputs but separate temporary
state directories. A missing dependency is not a regression in the new code.
Compare Git status before and after the runtime probes; never reset, stash or
clean the operator's changes. Keep raw captures outside the repo and remove
private paths, hosts and credentials from shared excerpts.

## Report

Lead with PASS, FAIL, BLOCKED or SKIP, then state the claim being checked.
List the exact command, exit code and short output excerpt that supports each
conclusion. Mark fixture probes and separate routing, execution, rendering and
live-integration evidence. Name skipped paths and explain the limitation.
Do not claim the entire HAL or MQ stack is healthy from one successful probe.
