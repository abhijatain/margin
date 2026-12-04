# Instructions for AI coding agents

Read by Claude Code at the start of every session. Other agents read `AGENTS.md`, which points here. Keep this file under 150 lines: detailed rules live in `.claude/rules/` (loaded when you touch matching files) and procedures in `.claude/skills/`.

Module map and allowed dependencies: `docs/architecture.md`. Decisions: `docs/adr/`. Acceptance criteria: the GitHub issue you are working on. Maintainers may add private context in `CLAUDE.local.md` (not committed). If these files and this one disagree, the docs win; point out the conflict in your PR.

## Project in one paragraph

Margin is an AI business consultant for small businesses (shops, online stores, service businesses), starting with India and built to work in other countries too. Owners describe a problem and upload data (Excel/CSV or photos of handwritten records). The consultant diagnoses causes, proposes tasks that fit their budget and time, tests changes and tracks results. Stack: FastAPI + SQLAlchemy + Postgres + Celery/Redis (backend, managed with uv), Next.js + TypeScript + Tailwind (web, managed with pnpm), files in Google Cloud Storage, all in Docker behind Caddy on a Google Cloud VM.

## Commands

```bash
make setup                 # first-time setup
make up                    # start everything with docker compose
make check                 # fast: format + lint + types on changed files (seconds)
make lint                  # full lint, types, import contracts, architecture tests
make test                  # all backend + frontend tests (prints failures only)
make test-one path=backend/app/modules/tasks/tests/test_service.py
make types                 # regenerate web/lib/api from the backend OpenAPI schema
make migrate msg="add due date to tasks"
make evals                 # AI evaluation set (needs ANTHROPIC_API_KEY)
```

Backend dependencies: `uv add <pkg>` (never `pip install`). Frontend: `pnpm add <pkg>`.

**A task is finished only when `make lint` and `make test` pass.** A Stop hook runs the checks and will send you back if they fail.

## How to work on a task

1. **Start from the issue** and its acceptance criteria. Do only what it asks.
2. **Unclear or contradicts the docs? Stop and ask.** Never guess business rules, limits, wording or security.
3. **Plan first.** List:
   - files and modules you'll change
   - any new endpoint, interface, migration or dependency
   - the tests you'll add
   Over ~400 changed lines: propose a split.
4. **New module or new pattern?** Read `docs/architecture.md` and copy the structure of the golden module `backend/app/modules/tasks/`.
5. **Branch:** `feature/<issue>-<name>`, `fix/<issue>-<name>`, or `hotfix/<version>` (Git Flow).
6. **Tests:**
   - **Bugs:** a failing test that reproduces the bug comes first.
   - **Features:** at least one test per acceptance criterion, plus an isolation test for every new endpoint.
   - **API tests:** black-box through the `TestApp` fixture over HTTP.
   - **Parsers and value types:** Hypothesis property tests.
   - **Never** `time.sleep`; use `FrozenClock`.
7. **Stay in scope.** No unrelated refactors, renames or formatting. Note other problems in the PR description instead.
8. **Before opening the PR:** run the reviewer subagent (`.claude/agents/reviewer.md`) or `/code-review`. Fix real findings; ignore style nitpicks that lint doesn't flag.
9. **PR description** (use the template):
   - what changed and why, and the issue number
   - which acceptance criterion each test covers
   - the results of `make lint`, `make test` (and `make evals` if relevant)
   - anything you were unsure about
10. **Commits** use Conventional Commits: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`.
11. **If CI fails twice on your PR, stop.** Write what you tried and what failed in the PR, and hand it to a person.

A person reviews and merges every PR. Never merge, push to `main` or `develop`, tag a release or deploy.

## Architecture rules

- **Modules:** code lives in `backend/app/modules/<module>/`.
  - Use other modules only through their `__init__.py` public functions, and only in the allowed direction shown in `docs/architecture.md`.
  - Never touch another module's tables.
  - To trigger work in a module above yours, publish an event.
- **Layers:** `router → service → repository → models`.
  - Routers have no database code.
  - Repositories have no business rules.
  - Services don't import FastAPI.
- **Interfaces:** storage, AI, email, time and data sources only through `core` interfaces, received by dependency injection. Never import from `app.adapters` in business code.
- **Isolation:** every query and endpoint is scoped by `business_id` via `current_business`.
- **Data:** connectors output only the 10 canonical categories. Money in integer paise, time in UTC, phones as `+91…`.
- **Parse, don't validate:** inputs use the value types in `core/types.py` (`PhoneNumber`, `Money`, `Email`, `IndianDate`…), never raw `str`. Validate once at the edge; services trust the types.
- **Side effects:** new create/change endpoints accept an `Idempotency-Key` (use the `core` dependency). New background jobs go through the outbox, never direct Celery calls.
- **Outside services:** only through adapters, every call with a timeout. Tests never call real services; use fakes or `respx`.
- **Errors:** raise specific exceptions with context (`raise X(...) from exc`). Don't log in the middle; the edge handler logs once.
- **Secrets:** typed `SecretStr`. Auth follows `docs/adr/0004-token-based-auth.md`; don't change it without a new ADR.
- **API contract:** change Pydantic schemas, then `make types`. Never edit `web/lib/api/` by hand.
- **Frontend:**
  - Design tokens only. Colour meanings are fixed: red problem, amber check, green good, blue main action, violet AI, grey everything else.
  - Loading, empty and error states on every page; works at 360 px wide.
  - No business logic in components.
  - No imports between feature folders.

These are checked by `import-linter`, `tests/architecture/`, ESLint and CI; breaking them fails the build.

## AI consultant code

- Workflows (fixed steps in code) for intake, mapping, photos, diagnosis and planning. Agent loop only for chat, max 8 tool calls per reply.
- Code checks AI output between steps: numbers must match tool results, tasks must fit budget and time.
- Claude plans, code calculates: all statistics, forecasts and models are registered analyses in `modules/analytics/analyses/` (pure functions, versioned, unit-tested). The AI only calls `run_analysis`; never let it compute numbers, write analysis code or run raw SQL.
- Tools call public service functions; data-changing tools create proposals the owner approves.
- Model names come from settings (`LLM_MODEL_SMALL`, `LLM_MODEL_LARGE`). Prompts are versioned files in `modules/consultant/prompts/`.
- Changing a prompt, tool, workflow or model: run `make evals`; the score must not drop.
- Never weaken safety rules: no medical doses, legal opinions, investment advice, illegal suggestions, or messages to people who didn't agree.

## Never

- Never commit secrets, `.env` files, or real customer or business data. Use only `tests/fixtures/`.
- Never edit a migration already on `develop`; write a new one.
- Never delete, skip or weaken tests, lint rules, import contracts, coverage thresholds or acceptance criteria to make your work pass. Rule changes are separate PRs with a reason, approved by the owner.
- Never add a dependency without saying why in the PR (what it saves, maintenance, licence).
- Never disable rate limits, permission checks, business-ID scoping or input validation.
- Never log passwords, tokens, full phone numbers or file contents.
- Never build "Coming soon" features unless the issue says so.
- Never use agent frameworks for the consultant; use the provider API directly.
- Never run destructive commands (drop databases, delete buckets, force-push) outside a local test environment.

## When you finish

Report briefly:
- what changed (files and modules)
- which acceptance criteria each test covers
- check results
- assumptions, anything left undone, and risks noticed

If you made a mistake a lint rule or test could have caught, suggest that rule in your report.
