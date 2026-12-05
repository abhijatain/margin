# Contributing to Margin

Thank you for your interest! This guide gets you from "I'd like to help" to a merged pull request. If anything here is unclear, ask in [Discussions](https://github.com/abhijatain/margin/discussions); that's a contribution too.

By taking part you agree to follow our [Code of Conduct](CODE_OF_CONDUCT.md).

## Ways to contribute

| You are… | You can… |
|---|---|
| A developer | Fix a bug, build a feature, improve tests, add a connector |
| A designer | Improve screens, empty states, accessibility, the design system |
| A writer | Improve docs, fix confusing wording in the app, write guides |
| A translator | Translate the interface into Hindi and other Indian languages (planned) |
| A small business owner | Try the app and tell us what's confusing or missing, in a Discussion or a bug report |
| A domain expert (accountant, consultant, retailer) | Improve the playbooks: common problems, proven fixes and the questions to ask, for your kind of business |

New here? Pick an issue labelled [`good first issue`](https://github.com/abhijatain/margin/issues?q=is%3Aopen+label%3A%22good+first+issue%22). Want something bigger? Try [`help wanted`](https://github.com/abhijatain/margin/issues?q=is%3Aopen+label%3A%22help+wanted%22).

## Before you start

- **Small fixes** (typos, small bugs, docs): open a pull request directly.
- **Anything bigger**: comment on the issue first, or open one. Describe what you plan to do and wait for a maintainer to agree on the approach. This avoids you spending time on something that can't be merged.
- **To claim an issue**, comment "I'd like to work on this". A maintainer will assign it to you. If there's no activity for 14 days, it may be reassigned.
- **New features** start as a user story with acceptance criteria ("As a… I want… so that…", then Given / When / Then). Use the "Feature request" issue form, which asks for both.

## Set up your environment

**Easiest: GitHub Codespaces.** On the repo page: Code → Codespaces → Create codespace. Everything is installed for you.

**On your machine** you need Docker and `make`:

```bash
git clone https://github.com/<your-username>/margin.git   # your fork
cd margin
make setup
make up        # web on http://localhost:3000, API on http://localhost:8000/docs
```

For editing backend code outside Docker, install [uv](https://docs.astral.sh/uv/); for the web app, install Node.js 24 and [pnpm](https://pnpm.io/) (see `web/README.md`). `make setup` prints the exact commands.

No API keys are needed for development: storage uses a local folder and the AI uses a built-in fake. Never use real customer or business data while developing; use the sample businesses in `backend/tests/fixtures/`.

## How we work

We use **Git Flow**:

- `main` holds released code only.
- `develop` is where work comes together.
- You branch from `develop`, and your pull request goes back into `develop`.

```bash
git checkout develop
git pull upstream develop
git checkout -b feature/123-short-description   # or fix/123-short-description
```

**Branch names:**
- `feature/<issue>-<name>` for new work
- `fix/<issue>-<name>` for bug fixes
- `docs/<name>` for documentation only

**Commit messages** follow [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add CSV column mapping preview
fix: parse amounts written as 1,20,000.50
docs: explain how to add a connector
test: cover expired refresh tokens
refactor: move date parsing into IndianDate
chore: update ruff
```

**Sign off every commit** (Developer Certificate of Origin). It confirms you have the right to submit the code under the project's licence:

```bash
git commit -s -m "feat: add CSV column mapping preview"
```

This adds a `Signed-off-by: Your Name <you@example.com>` line. A check on each pull request confirms it. See [developercertificate.org](https://developercertificate.org/) for what it means.

## Making your change

Read these first for anything more than a small fix:

- [docs/architecture.md](docs/architecture.md): modules, layers, what may depend on what
- [CLAUDE.md](CLAUDE.md): the project's coding rules in short form (written for AI agents, useful for people too)

**The short version:**

1. **Tests come with every change.**
   - **Bug fixes:** start with a test that fails because of the bug.
   - **Features:** add tests for each acceptance criterion.
2. **Stay within module boundaries:**
   - Use other modules only through their public functions.
   - Every query is scoped to one business.
3. **Use the value types** (`PhoneNumber`, `Money`, `IndianDate`…) for inputs, not plain strings.
4. **UI changes:**
   - Use the design tokens.
   - Include loading, empty and error states.
   - Make sure the page works on a 360 px-wide phone screen.
5. **Keep pull requests small:** under ~400 changed lines where possible. Split bigger work.
6. **Run the checks before pushing:**

```bash
make check     # fast, on changed files
make lint      # full lint, types and architecture checks
make test      # all tests
```

`pre-commit` runs formatting and linting automatically on each commit after `make setup`.

## Opening a pull request

- Target the **`develop`** branch.
- Fill in the pull request template:
  - what changed and why
  - which issue it closes
  - how you tested it
  - screenshots for UI changes
- Keep the description factual; reviewers read many pull requests.
- CI must pass. If it fails and you're not sure why, say so in the pull request; we'll help.

**What happens next**
- A maintainer reviews within about 5 working days, usually sooner.
- Expect questions and requested changes. That's normal and not a judgement of you.
- When approved, a maintainer squash-merges it. Your change appears in the next release notes, and you appear in the contributors list.

## AI-assisted contributions

You're welcome to use AI coding tools. The same rules apply as for any other code, plus:

- **You are responsible** for every line you submit. Read it, understand it, and be able to explain it in review.
- **Say so in the pull request** if a substantial part was generated with AI, and which tool you used. This helps reviewers, not to judge you.
- **The repo's agent instructions apply.** [`CLAUDE.md`](CLAUDE.md) (also read through `AGENTS.md`) and `.claude/` contain rules for AI agents: scope, tests, boundaries, and things they must never do. Point your tool at them.
- **Don't submit unreviewed bulk changes:** mass reformatting, speculative refactors, or many near-identical pull requests. They will be closed.
- **Never weaken tests, lint rules or acceptance criteria to make generated code pass.**

## Reporting bugs and requesting features

- **Bugs:** use the [bug report form](https://github.com/abhijatain/margin/issues/new?template=bug.yml). Include:
  - steps to reproduce
  - what you expected and what happened
  - screenshots
  - your browser or device
- **Features:** use the [feature request form](https://github.com/abhijatain/margin/issues/new?template=feature.yml). Describe the problem from a business owner's point of view first, then your idea.
- **Questions and open-ended ideas:** [Discussions](https://github.com/abhijatain/margin/discussions), not issues.
- **Security vulnerabilities:** never in public. See [SECURITY.md](SECURITY.md).

## Improving the consultant's knowledge

The playbooks (common problems, proven fixes, questions to ask and mistakes to watch for, by business type) are some of the most valuable contributions. They live in `backend/app/modules/consultant/knowledge/`. If you know a kind of business well, a pull request or a Discussion with your knowledge is very welcome. Changes to prompts or playbooks must keep the AI evaluation score from dropping (`make evals`; maintainers can run it for you if you don't have an API key).

## Recognition

Every merged contribution is credited in the release notes and the GitHub contributors graph. Regular contributors may be invited to become maintainers; see [GOVERNANCE.md](GOVERNANCE.md).

Thank you for helping small businesses get better tools.
