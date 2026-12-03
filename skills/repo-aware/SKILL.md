---
name: repo-aware
description: Use when inspecting, explaining, planning, reviewing, or changing mq-hal with repository-specific context.
---

# Repo Aware

Use this skill to keep work grounded in mq-hal's actual local HAL router architecture.

## Evals

### Should trigger

- "explain mq-hal's architecture"
- "what surfaces does mq-hal have?"
- "plan a change that spans the repo"
- "I'm new to mq-hal — where do I start?"

### Should not trigger

- "change intent routing" → use `hal-router-safety-maintainer`
- "is it ready to release?" → use `release-readiness`
- "docs only" → use `docs-maintainer`

## Claude Code Usage

Claude Code can run this through the project slash command:

```text
/repo-aware <task>
```

The command reads the canonical Codex skill from:

```text
/Users/mansys/.codex/skills/repo-aware/SKILL.md
```

Then it applies the mq-hal-specific notes in this file when the task is inside
this repo.

## What This Repo Is

`mq-hal` is a local macOS HAL-style command router. It takes natural language, asks Ollama for a strict JSON intent, then routes that intent through safe Python code and whitelisted local actions. The model never runs shell directly.

Primary surfaces:

- `bin/mq-hal` for the public command wrapper and subcommand dispatch
- `scripts/hal.py` for intent schema, deterministic fallback, repo selection, and routing
- `scripts/*.py` for read-only reports, doctor summary, fix planning, timeline, and memory
- `prompts/system.txt`, `prompts/doctor-summary.txt`, and `prompts/fix-planner.txt` for model behavior
- `config/repos.json` for known local repos
- `tests/*-smoke.sh` for command contract checks
- `docs/hal-command-surface.md`, `docs/INTEGRATION.md`, and `docs/index.html` for public docs

## First Inspection

Start with:

```bash
git status --short
rg --files
sed -n '1,240p' README.md
sed -n '1,220p' bin/mq-hal
sed -n '1,260p' scripts/hal.py
```

If changing routing or safety, inspect:

```bash
rg "ALLOWED_INTENTS|ALLOWED_MQLAUNCH|subprocess|shell|confirm|repo" scripts/hal.py scripts/*.py
sed -n '1,220p' prompts/system.txt
sed -n '1,220p' tests/hal-router-smoke.sh
```

## Verification

Use focused checks:

```bash
python3 -m py_compile scripts/hal.py
./tests/hal-router-smoke.sh
./tests/smoke.sh
```

For broader changes:

```bash
./release-check.sh
```

## Gotchas

- `bin/mq-hal` has two surfaces. `mq-hal <word> --repo X` works only if
  `<word>` has a `case` arm in `bin/mq-hal`. Otherwise it falls through to the
  prompt router in `scripts/hal.py`, whose argparse rejects `--repo` (exit 2).
- The prompt router resolves an unknown repo name silently to `default_repo`
  (macos-scripts) and exits 0. A wrong repo name therefore looks like success.
- Callers such as mq-mcp's `hal_repo_report` need real subcommands, not
  intents. When a caller needs a new mode, add a `case` arm here and document it
  in `docs/COMMAND_SURFACE.md`.

## Guardrails

- Preserve the rule that Ollama returns intent JSON and Python decides what is allowed.
- Do not add direct shell execution from model output.
- Keep repo actions scoped to configured repos in `config/repos.json`.
- Keep write or risky actions behind explicit confirmation.
- Prefer deterministic fallback behavior when Ollama is unavailable.
- Update docs and smoke tests when command behavior changes.
