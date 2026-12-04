# Architecture

How Margin is built: the running pieces, the modules inside the backend and which may depend on which, how data flows and is versioned, and how the AI consultant works. Agents and people read this before adding a module, an endpoint or a connector.

This file describes **what is**. The rules for **how to change it** are in [CONTRIBUTING.md](../CONTRIBUTING.md) and [CLAUDE.md](../CLAUDE.md). Decisions and their reasons are in [adr/](adr/).

---

## 1. Running pieces

Everything runs as Docker containers on one Google Cloud VM (Mumbai, `asia-south1`). Files live in Google Cloud Storage in the same region.

```mermaid
flowchart LR
    owner([Owner's browser]) -->|HTTPS| caddy[Caddy<br/>HTTPS + routing]
    caddy -->|/| web[web<br/>Next.js]
    caddy -->|/api/*| api[api<br/>FastAPI]
    web -->|/api/v1| api
    api --> pg[(Postgres)]
    api --> redis[(Redis<br/>job queue)]
    redis --> worker[worker<br/>Celery]
    worker --> pg
    api --> gcs[(Google Cloud<br/>Storage)]
    worker --> gcs
    api --> llm{{Claude API}}
    worker --> llm
    backup[backup] --> pg
    backup --> gcsb[(GCS backup<br/>bucket)]
```

| Container | Role | Notes |
|---|---|---|
| `caddy` | Public entry point, automatic HTTPS | Only container with open ports (80, 443) |
| `web` | Next.js app | Server-renders pages; calls the API |
| `api` | FastAPI app | All business logic; runs `alembic upgrade head` on start |
| `worker` | Celery worker | Slow jobs: parsing uploads, reading photos, diagnosis runs |
| `postgres` | Database | Single database, one schema; data volume on the VM disk |
| `redis` | Job queue and short-lived cache | No permanent data |
| `backup` | Nightly `pg_dump` to a separate GCS bucket | Restore drill before v1.0 |

**Environments:** local (`docker compose` on a laptop, `STORAGE=local`, `LLM=fake` allowed), staging (`develop` branch, `staging.<domain>`), production (tagged releases from `main`, `app.<domain>`). Staging is live from v0.1, so deployment is practised from the first release, not the last.

**Health check:** `GET /api/health` returns `200` only when the API can reach Postgres and Redis, with each check's status in the body. Docker health checks, the deploy script (waits for healthy before switching) and the uptime monitor all use it. It needs no login and returns no business data.

**Settings** load in layers, later ones overriding earlier ones:
1. `config/base.yaml`: defaults shared by every environment
2. `config/<APP_ENV>.yaml`: `local`, `staging` or `production`
3. environment variables, for secrets and anything set per server

Secrets (API keys, database password, token signing key) come only from environment variables. In code they are Pydantic `SecretStr`, which prints as `**********`, so they can't leak into logs.

**Docker images** are built in stages: dependencies are installed in a cached layer (from `uv.lock` / `pnpm-lock.yaml`), then the code is copied in. The final image contains no build tools and runs as a non-root user.

---

## 2. Backend modules

The backend is a **modular monolith**: one deployable app split into modules that each own a business area and its tables.

| Module | Owns | Public service functions (examples) |
|---|---|---|
| `core` | Config, DB session, security, logging, errors, interfaces, event bus, value types, outbox, idempotency keys, lineage links | — (shared infrastructure, no business meaning) |
| `accounts` | Users, refresh tokens, devices, roles | `get_current_user`, `require_role` |
| `shops` | Business profile, settings, team | `get_business`, `current_business` |
| `intake` | Intake questions, answers, profile summary | `next_questions`, `save_answer`, `profile_summary` |
| `data` | Sources, uploads, column mappings, canonical records (10 categories), quality reports | `create_source`, `category_counts`, `records_for_analysis` |
| `analytics` | Analysis registry, analysis runs and results, trained models and their metadata | `run_analysis`, `latest_result`, `available_analyses` |
| `problems` | Problems, tracked number and goal, diagnosis results | `create_problem`, `save_diagnosis`, `list_problems` |
| `tasks` | Tasks, statuses, due dates, Today page queries | `propose_task`, `approve_task`, `update_status`, `today` |
| `experiments` | Test setups, groups, results, playbook | `create_test`, `evaluate`, `playbook_entries` |
| `services` | Paid service requests, "notify me" interest | `request_service`, `register_interest` |
| `consultant` | Chat, prompts, tools, AI workflows (diagnosis, planning) | `reply`, `run_diagnosis`, `propose_plan` |
| `admin` | Internal dashboards | Read-only use of other modules' public functions |

### Allowed dependencies

A module may use the **public service functions** of modules **below** it. Never above, never sideways unless shown.

```mermaid
flowchart TB
    admin --> consultant
    consultant --> experiments
    consultant --> tasks
    consultant --> problems
    consultant --> intake
    consultant --> analytics
    experiments --> tasks
    experiments --> analytics
    tasks --> problems
    problems --> analytics
    analytics --> data
    problems --> shops
    intake --> shops
    data --> shops
    services --> shops
    shops --> accounts
    accounts --> core
```

- `consultant` sits near the top because it orchestrates: it reads from many modules and writes through their public functions. Nothing below it imports `consultant`.
- When a lower module needs the consultant to act (e.g. a new problem should trigger diagnosis), it **publishes an event** (`ProblemCreated`) and `consultant` listens. That keeps arrows pointing one way.
- `admin` may read anything through public functions but owns no business rules.
- These rules are enforced by `import-linter` contracts in CI (section 11).

### Layers inside each module

```
router.py      → service.py → repository.py → models.py
(HTTP only)      (decisions)   (queries)        (tables)
schemas.py: request/response models used by router and service
events.py:  events this module publishes
```

Other modules may import only from a module's `__init__.py`, which re-exports its public service functions and schemas.

### The golden module

`modules/tasks/` is the **reference implementation**. It shows every pattern a module needs: router, service, repository and models; business-ID scoping; a published event; pagination; the error format; unit, integration and isolation tests. New modules start as a copy of its structure.

---

## 3. Authentication

Login is **token-based**, so the same API serves the web app now and the mobile app later. Revocation still takes effect immediately.

| Piece | Details |
|---|---|
| Passwords | Hashed with **Argon2id** (`argon2-cffi`). Comparisons are constant-time. |
| Access token | Signed JWT, valid **15 minutes**. Carries user ID, business ID, role and the user's `token_version`. |
| Refresh token | Random value, valid **30 days** from last use. Stored in the database **only as a hash**, with device and last-used time. **Rotated on every use**: using an old one revokes the whole family (theft detection). |
| Immediate revocation | Each user has a `token_version`. Removing a staff member, resetting a password or "log out everywhere" increments it and deletes their refresh tokens. Every request checks the token's version against the current one (cached in Redis for 60 seconds, cleared on change). |
| Web app | Tokens live in `HttpOnly`, `Secure`, `SameSite=Lax` cookies set by the API; JavaScript never sees them. Requests that change data also need a CSRF token. |
| Mobile app (later) | Same tokens, sent in the `Authorization: Bearer` header and stored in the phone's secure storage. |
| Signing key | From settings (`SecretStr`), rotatable: tokens carry a key ID so the old key keeps working until its tokens expire. |

Login, refresh and password-reset endpoints are rate-limited. The reason for choosing tokens over server sessions is recorded in [ADR 0004](adr/0004-token-based-auth.md).

---

## 4. Events and background jobs

Events are plain dataclasses published through `core.events`. In v1.0 they run in-process right after the database transaction commits. Handlers that do slow work create a background job through the outbox (below).

### Outbox: jobs are never lost

A job is **written to the `outbox` table in the same database transaction** as the change that needs it, e.g. the upload record and its "parse this file" job. A small relay process moves new outbox rows to Celery and marks them sent. If Redis or the worker is down, the job waits safely in Postgres and is sent when they're back; nothing is lost between "saved" and "queued".

- Workers record each job's status (`queued`, `running`, `done`, `failed`, `needs_review`), so the UI can show progress.
- Failed jobs retry with increasing delays (1, 5, 25 minutes), then stop at `failed` and alert the admin.
- Every job is **idempotent**: running it twice gives the same result.

### Idempotency: actions never happen twice

A double-click, a flaky mobile connection or a client retry must not create two problems, approve a plan twice or (later) send a WhatsApp message twice.

- Requests that create or change things accept an `Idempotency-Key` header. The web app generates one per form submission.
- The API stores the key with the response for **24 hours**. The same key with the same request returns the stored response; the same key with a different request is rejected (`409`).
- Uploaded files are also de-duplicated by checksum per business: uploading the same file again offers to reuse the existing one.
- Anything that contacts customers in later phases (WhatsApp, email outreach) records a send key per message **before** sending, so a retry can never send twice.

### Event list

| Event | Published by | Handled by |
|---|---|---|
| `SourceProcessed` | `data` | `analytics` (re-run standard analyses), `problems` (re-measure tracked numbers) |
| `AnalysisFinished` | `analytics` | `consultant` (refresh data summary), `tasks` (Today page alert for unusual numbers) |
| `ProblemCreated` | `problems` | `consultant` (start follow-up questions, then diagnosis) |
| `TaskCompleted` | `tasks` | `experiments` (close test window), `problems` (update status) |
| `TestFinished` | `experiments` | `experiments` (playbook entry), `tasks` (Today page alert) |
| `InterestRegistered` | `services` | `admin` (counts) |

---

## 5. Interfaces and adapters

External services and anything hard to test sit behind interfaces in `core/interfaces.py`. Adapters live in `adapters/` and are chosen once, in `main.py`, from settings.

| Interface | Production | Local / tests |
|---|---|---|
| `FileStorage` | `GcsStorage` | `LocalStorage`, `FakeStorage` |
| `LLMProvider` | `ClaudeProvider` | `FakeLLM` (scripted replies) |
| `DataSource` | `ExcelCsvSource`, `PhotoSource` | Same, with fixture files |
| `Notifier` | `EmailNotifier` | `ConsoleNotifier` |
| `Clock` | `SystemClock` | `FrozenClock` |

Every adapter that calls an outside service (Claude, GCS, email) sets a **timeout** on each call and retries only safe failures (timeouts, 429, 5xx) with increasing delays. In tests these services are replaced by fakes or by a fake HTTP server (`respx`); tests never call real external services.

Every adapter of the same interface passes the same **contract tests** in `tests/contracts/`.

---

## 6. Data flow

```mermaid
flowchart LR
    up[Excel / CSV / photo] --> api1[api: create source,<br/>store original in GCS]
    api1 --> ob[(outbox row,<br/>same transaction)]
    ob --> job[[worker job]]
    job --> parse[DataSource adapter<br/>reads raw input]
    parse --> map[column mapping<br/>+ cleaning]
    map --> canon[(canonical tables<br/>10 categories)]
    map --> qr[quality report]
    canon --> evt((SourceProcessed))
    evt --> sum[data summaries]
    sum --> cons[consultant]
```

- The original file is always kept, so a source can be re-processed when cleaning improves.
- Every canonical record carries `business_id`, `source_id`, `source_row`, `confidence` and `created_at`.
- Canonical records are **never edited or deleted in place**. Corrections and re-uploads create new versions (section 8).
- Analysis (trends, customer groups, forecasts, test results) runs in the `analytics` module as **plain Python and SQL**, not the AI (section 7). The AI receives analysis results, never raw rows in bulk.

### Canonical categories

```mermaid
erDiagram
    BUSINESS ||--o{ SOURCE : has
    SOURCE ||--o{ SALE : produces
    BUSINESS ||--o{ CUSTOMER : has
    BUSINESS ||--o{ PRODUCT : sells
    BUSINESS ||--o{ SUPPLIER : buys_from
    SUPPLIER ||--o{ PURCHASE : supplies
    BUSINESS ||--o{ EXPENSE : pays
    BUSINESS ||--o{ PAYMENT : receives
    BUSINESS ||--o{ ORDER : takes
    BUSINESS ||--o{ STAFF : employs
    BUSINESS ||--o{ LEAD : gets
    CUSTOMER ||--o{ SALE : makes
    SALE ||--o{ SALE_ITEM : contains
    PRODUCT ||--o{ SALE_ITEM : in
```

---

## 7. Analytics: Claude plans, code calculates

Claude never calculates numbers, trains models or writes analysis code at runtime. It chooses **which analysis** to run and **explains the result**; the `analytics` module does the maths with deterministic Python. Reasoning in [ADR 0005](adr/0005-claude-plans-code-calculates.md).

```mermaid
flowchart LR
    q[Owner's problem<br/>or question] --> pick[Claude picks analyses<br/>+ parameters]
    pick --> gate1{Enough data?}
    gate1 -- no --> need[Say what data is missing<br/>+ task to collect it]
    gate1 -- yes --> run[[worker: run analysis<br/>pandas · statsmodels · sklearn]]
    run --> res[(result: numbers,<br/>confidence, chart spec)]
    res --> explain[Claude explains<br/>+ proposes tasks]
    explain --> gate2{Every number<br/>in a result?}
    gate2 -- yes --> owner[Shown to owner]
    gate2 -- no --> retry[Retry once,<br/>then human review]
```

### The analysis registry

Each analysis is a registered class in `modules/analytics/analyses/` with:

| Part | Purpose |
|---|---|
| `name`, `version` | Stored with every result, so old results can be explained and re-run |
| `Params` (Pydantic) | What Claude may set: date range, product, group, metric. Nothing else. |
| `requirements` | Minimum data, e.g. "8 weeks of sales" or "50 customers with phone numbers". Checked before running; failure returns what's missing. |
| `run(records, params) -> Result` | Pure function: no database, no network, no clock. Unit-tested with known answers. |
| `Result` (Pydantic) | Numbers, confidence or interval, a plain-language label ("Not sure yet"), and a chart spec the web app draws |

Claude sees the registry as **one tool**, `run_analysis(name, params)`, plus `list_analyses`. It cannot run arbitrary SQL or Python.

### Analyses in v1.0

| Analysis | Method | Release |
|---|---|---|
| Breakdown and trend (sales, expenses, any category, by period/product/customer/payment) | SQL aggregates, week-on-week and year-on-year change, festival calendar | v0.4 |
| What changed, and when | Change-point detection on weekly series; ranks the products or customers that explain most of the change | v0.5 |
| Customer groups | Recency, frequency and spend (RFM) with rules adjusted by business type | v0.5 |
| Unusual numbers | Robust z-scores and seasonal baselines for cash, expenses, stock | v0.5 |
| What sells together | Association rules on baskets (needs itemised bills) | v0.5 |
| Test results | A/B: two-proportion or Welch test, with minimum detectable effect; before/after: difference-in-differences with last year or a control group | v0.6 |
| Demand forecast and reorder point | Statistical models (exponential smoothing, Croston for irregular sellers); LightGBM when history allows; must beat a naive baseline | v1.0 |

After v1.0: automatic model search for larger businesses, sandboxed code for one-off questions (Explorer AI), and learning across businesses (only with consent).

### Results and models

- Results are stored in `analysis_results` with business ID, analysis name and version, parameters, the data window and a hash of the input. The same input and version returns the stored result instead of recalculating.
- Trained models (forecasts) are saved to file storage under the business's folder, with a model card row in Postgres: data window, backtest error, baseline error, created date. A model that doesn't beat the baseline is never shown; the baseline is.
- Standard analyses re-run in the background after `SourceProcessed`; ad hoc ones run when Claude or the owner asks. Long runs (over 2 seconds) go through the outbox like any other job.

### Testing analytics

- Each analysis has unit tests with textbook examples or hand-calculated answers.
- `evals/` includes **synthetic businesses with planted patterns** (a supplier price rise in week 12, a regular customer group that stopped coming after a competitor opened). An eval passes only if the analysis finds the pattern **and** Claude's explanation names it correctly.
- Property tests (Hypothesis) check invariants: groups cover every customer exactly once, shares add up to 100%, results don't change when rows are reordered.

---

## 8. Data versioning and lineage

Every number, recommendation and result can be traced back to the exact data, code and AI step that produced it, and forward to everything built on it. It works like MLflow's run tracking, extended to business decisions. Reasoning in [ADR 0006](adr/0006-data-versioning-and-lineage.md).

```mermaid
flowchart LR
    src[Upload<br/>source + checksum] --> dv[(Data version)]
    dv --> run[Analysis or<br/>model run]
    run --> res[(Result)]
    res --> ai[AI step<br/>prompt + model]
    ai --> diag[Diagnosis<br/>causes]
    diag --> task[Tasks]
    task --> test[Test]
    dv2[(Later data<br/>version)] --> verdict[Verdict run]
    test --> verdict
    verdict --> pb[Playbook<br/>entry]
```

### What is versioned

| Thing | How it is versioned | Stored |
|---|---|---|
| Uploaded file | Immutable source row with SHA-256 checksum; original file kept in storage | `sources` |
| Canonical record | Append-only. A correction inserts a new row and sets `replaced_by` on the old one; nothing is updated or deleted in place (except a full business or customer deletion, see below) | category tables |
| Data version | A snapshot per business and category: which records were active, identified by a hash of their IDs. Created after every processed source or correction | `data_versions` |
| Code | Git commit of the running build (`GIT_SHA` setting), saved with every run | on each run |
| Analysis or model run | Analysis name and version, parameters, data version, input hash, git commit, result. Models add a model card (data window, backtest score, baseline score) | `analysis_runs`, `model_cards` |
| AI step | Prompt version, model name, input result IDs, output IDs, tokens used | `llm_calls` |
| Decisions | Diagnosis causes, tasks, tests, verdicts and playbook entries, each with the IDs of what they came from | their own tables |

### The lineage table

One table, `lineage_links`, records every edge: `from_type, from_id → to_type, to_id`, a `relation`, `business_id` and `created_at`. Every edge points **the way information flows**, from the thing used to the thing made from it:

| Relation | Example |
|---|---|
| `produced` | source → data version; analysis run → result |
| `used_by` | data version → analysis run or AI step |
| `evidence_for` | result → diagnosis cause |
| `addressed_by` | cause → task |
| `tested_by` | task → test |
| `replaced_by` | old record version → new version | The model follows the W3C PROV idea of things, activities and who did them.

- Links are written by service code **in the same transaction** as the row they describe, through one helper: `core.lineage.link(...)`. Recording the same link twice stores it once.
- Links are never edited or deleted: a Postgres trigger (`margin_append_only`) rejects it. The only exception is deleting personal data, which first calls `core.lineage.allow_rewrite()` for that one transaction. If something is replaced, a new `replaced_by` link is added.
- Queries walk the graph in both directions:
  - **Backward** ("why did you recommend this?"): task → cause → results → data version → sources.
  - **Forward** ("this upload had wrong dates; what did it affect?"): source → data versions → runs → diagnoses → tasks → tests. Affected items are marked **"Needs re-checking"** and their runs can be repeated on the corrected data.

### What owners see

- **Tap any number:** the analysis, date range, data version and source files it came from.
- **"How we got here"** on each problem: a timeline from data to diagnosis, plan, tests and results.
- **When new data arrives:** "This diagnosis used data up to 30 Oct. Re-run with data up to 30 Nov?", then a side-by-side comparison of old and new results.

### Deletion

Lineage never blocks a person's rights. Deleting a business removes all of its rows, links and files. Deleting one customer's records (on request) removes those records and replaces their IDs in links with a "deleted" marker, so the rest of the chain still makes sense without personal data.

### MLflow

The product's lineage lives in Postgres because it holds each business's data, must be separated by business, is shown in the app, and must be deletable. MLflow (or a similar tracker) may be used **by developers** to compare forecasting methods on the synthetic test businesses before a method joins the analysis registry. It never holds real business data.

### When it is built

| Release | Lineage added |
|---|---|
| v0.1 (database PR) | `lineage_links` table and `core.lineage.link`; `GIT_SHA` setting; base model rules for append-only tables |
| v0.4 | Sources, append-only records, data versions, analysis runs |
| v0.3–v0.5 | AI steps (`llm_calls`), diagnosis, tasks |
| v0.6 | Tests, verdicts, playbook entries; "How we got here" view |
| v0.9 | Forward impact checks ("Needs re-checking") and re-run comparison |

---

## 9. The AI consultant

The consultant uses **workflows** (fixed steps in code) wherever the steps are known, and an **agent loop** only for open-ended chat.

| Capability | Pattern | Model |
|---|---|---|
| Intake follow-up questions | Workflow: pick next questions in code, AI only words them | Small, fast model |
| Column mapping suggestions | Workflow: AI suggests, code validates against types | Small, fast model |
| Reading photos of records | Workflow: AI extracts, code validates totals and dates, low confidence goes to review | Vision-capable model |
| Diagnosis | Workflow: run standard analyses → AI picks follow-up analyses (max 5) → AI proposes causes → code checks every cited number is in a result → save | Most capable model |
| Plan of tasks | Workflow: AI proposes tasks → code filters by budget and time → owner approves | Most capable model |
| Chat | Agent loop with tools, max 8 tool calls per reply | Routed: small model for simple questions, capable model otherwise |

Rules that apply everywhere:
- **Gates between steps.** Code checks the AI's output before the next step: numbers must match tool results, tasks must fit budget, extracted totals must add up.
- **Tools call public service functions,** so the AI has exactly the permissions of the logged-in user's business.
- **Data-changing tools create proposals** that the owner approves.
- **Prompts are versioned files** in `modules/consultant/prompts/`. The prompt version and model name are logged with every reply.
- **Model names live in settings** (`LLM_MODEL_SMALL`, `LLM_MODEL_LARGE`), never in code.
- **Evaluations** in `evals/` cover each workflow and chat, including safety cases.

---

## 10. Frontend structure

```
web/
  app/                 routes only: (auth)/, (app)/today, (app)/problems/[id], …
  features/<module>/   components, hooks and API calls for one backend module
  components/          shared UI built from Design C tokens (Button, Card, Table, Pill…)
  lib/api/             generated from the backend OpenAPI schema; never edited by hand
  lib/design/          tokens: colours (with fixed meanings), spacing, type
```

- A feature folder may import from `components/` and `lib/`, never from another feature folder.
- Pages compose features; they hold no logic of their own.

---

## 11. How the architecture is enforced

| Rule | Enforced by |
|---|---|
| Module dependency direction (section 2) | `import-linter` **layers** contract over `app.modules` |
| Layers inside a module (router → service → repository → models) | `import-linter` contract per module |
| Routers don't touch the database; services don't import FastAPI | Architecture tests in `tests/architecture/` (walk the code and fail on forbidden imports) |
| No imports of adapters in business code | `import-linter` forbidden contract: `app.modules` must not import `app.adapters` |
| Every endpoint scoped by business | Isolation test suite runs every endpoint with another business's IDs |
| API and frontend types match | CI regenerates `web/lib/api` and fails if it differs |
| Frontend features stay separate | ESLint import rules |
| Value types used at the edges (no raw `str` for phones, money, emails in schemas) | Architecture test scanning Pydantic schemas |
| Analyses are pure functions (no database, network or clock) | `import-linter`: `analytics.analyses` may import only `core.types`, pandas, numpy, statsmodels, scikit-learn, LightGBM, statsforecast |
| Numbers in AI replies come from analysis or tool results | Gate in the consultant workflow, plus eval cases |
| Canonical records and lineage links are append-only | Postgres trigger `margin_append_only` rejects `UPDATE` and `DELETE` unless the transaction called `allow_rewrite()` (lineage links from v0.1; canonical records from v0.4, which also permit setting `replaced_by`) |
| Every run, AI step and decision has lineage | Integration tests check that creating each one also creates its `lineage_links` rows |
| Jobs created only through the outbox | `import-linter`: business code must not import Celery directly |
| Rule files can't be loosened quietly | `CODEOWNERS` requires the owner's approval for `CLAUDE.md`, `.claude/`, `.importlinter`, lint configs and `tests/architecture/` |

When a contract needs to change, change this file and the contract in the same PR, with an ADR if the reason isn't obvious.
