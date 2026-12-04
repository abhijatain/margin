<div align="center">

<!-- Logo goes here once designed: <img src="assets/logo.svg" alt="Margin" width="88" height="88"> -->

# Margin

**An open-source AI business consultant for small businesses.**
Describe a problem in your own words, add your data, and get a diagnosis, a plan you can afford, and proof of what worked.

[![CI](https://github.com/abhijatain/margin/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/abhijatain/margin/actions/workflows/ci.yml)
[![License](https://img.shields.io/github/license/abhijatain/margin)](LICENSE)
[![Release](https://img.shields.io/github/v/release/abhijatain/margin?include_prereleases)](https://github.com/abhijatain/margin/releases)
[![Good first issues](https://img.shields.io/github/issues/abhijatain/margin/good%20first%20issue?label=good%20first%20issues)](https://github.com/abhijatain/margin/issues?q=is%3Aopen+label%3A%22good+first+issue%22)
[![Discussions](https://img.shields.io/github/discussions/abhijatain/margin)](https://github.com/abhijatain/margin/discussions)

[Website](https://YOUR-DOMAIN) · [Docs](docs/README.md) · [Roadmap](https://github.com/users/abhijatain/projects/1) · [Discussions](https://github.com/abhijatain/margin/discussions) · [Contributing](CONTRIBUTING.md)

</div>

<!-- Add a real screenshot or short GIF of the Today page once the UI exists: assets/screenshot-today.png (1600×1000) -->

## Why

Most small businesses (shops, online stores, service businesses like rentals and repairs) can't afford a consultant, and their data sits in Tally, Excel sheets and handwritten registers. Margin reads that data, asks the right questions about the business and its area, and works through a problem the way a good consultant would. It doesn't stop at advice: every suggestion becomes a task, every task can be tested, and the results show what actually worked.

## Features

| | |
|---|---|
| **Problem → plan → results** | Describe a problem in Hindi, English or Hinglish. The consultant finds the likely cause with evidence, proposes tasks that fit your budget and time, and tracks the number that matters. |
| **Works with messy data** | Upload Excel or CSV, or photograph handwritten registers and bills. Everything is sorted into clear categories: sales, customers, stock, suppliers, purchases, expenses and more. |
| **Honest testing** | Run A/B tests, pilots or before/after comparisons. Results say "not sure yet" when the data can't tell, so you don't act on luck. |
| **You stay in control** | The AI proposes; you approve. Nothing changes and no one is contacted without your say. |
| **Private by design** | Each business's data is strictly separated, stored in India, exportable and deletable at any time. |
| **Self-hostable** | One `docker compose up` on your own server. |

**Coming soon:** connectors for Tally, Google Sheets, Shopify, Zoho and popular Indian apps; a WhatsApp assistant; a lead generator; and Explorer AI for finding cheaper suppliers. See the [roadmap](https://github.com/users/abhijatain/projects/1).

## Project status

Early development, working towards **v1.0**. Expect breaking changes before then. See [releases](https://github.com/abhijatain/margin/releases) and the [changelog](CHANGELOG.md).

| Release | Theme | Status |
|---|---|---|
| v0.1 | Foundation: repo, CI, Docker, deploy | In progress |
| v0.2 | Accounts and shop setup | Planned |
| v0.3 | Know your business + consultant chat | Planned |
| v0.4 | Data: Excel/CSV and photos | Planned |
| v0.5 | Problems and plans | Planned |
| v0.6 | Tests and results | Planned |
| v0.7 | Services and coming-soon pages | Planned |
| v0.9 | Beta hardening | Planned |
| v1.0 | First public release | Planned |

## Quick start

You need [Docker](https://docs.docker.com/get-docker/) and `make`. Or open the repo in **GitHub Codespaces** (Code → Codespaces → Create) and everything is set up for you.

```bash
git clone https://github.com/abhijatain/margin.git
cd margin
make setup      # creates .env from .env.example and builds the images
make up         # starts web, api, worker, postgres and redis
```

Open http://localhost:3000. Without an AI key the app uses a built-in fake consultant, so you can explore everything offline. To use the real consultant, set `ANTHROPIC_API_KEY` in `.env`.

Run the checks:

```bash
make check      # fast format + lint on changed files
make test       # all tests
```

Deploying your own instance: see [docs/deploy.md](docs/deploy.md).

## How it's built

| Part | Technology |
|---|---|
| Web app | Next.js, TypeScript, Tailwind |
| API | FastAPI, Pydantic, SQLAlchemy, Alembic |
| Background jobs | Celery + Redis, with a Postgres outbox |
| Database | PostgreSQL |
| Files | Google Cloud Storage (local disk for development) |
| AI | Claude API, behind a replaceable interface |
| Deployment | Docker Compose behind Caddy |

The backend is a **modular monolith**: one deployable app split into modules with enforced boundaries. Read [docs/architecture.md](docs/architecture.md) for the module map, data flow and how the AI consultant works.

```
.
├── backend/            FastAPI app (modules/, core/, adapters/), tests, migrations
├── web/                Next.js app (app/, features/, components/, lib/)
├── evals/              AI evaluation scenarios
├── docs/               architecture, guidelines, user stories, risks, ADRs
├── deploy/             Caddyfile, backup and update scripts
├── .github/            CI workflows, issue and PR templates
├── .claude/            rules, skills and hooks for AI coding agents
├── docker-compose.yml
└── Makefile
```

## Contributing

Contributions of all kinds are welcome: code, bug reports, design, documentation, translations, and real-world feedback from people who run small businesses.

- Start with [CONTRIBUTING.md](CONTRIBUTING.md)
- Look for [good first issues](https://github.com/abhijatain/margin/issues?q=is%3Aopen+label%3A%22good+first+issue%22)
- Ask questions in [Discussions](https://github.com/abhijatain/margin/discussions)
- Read the [architecture](docs/architecture.md) before larger changes

Using an AI coding assistant? That's fine. See [AI-assisted contributions](CONTRIBUTING.md#ai-assisted-contributions).

## Community

- **Questions and ideas:** [GitHub Discussions](https://github.com/abhijatain/margin/discussions)
- **Bugs and feature requests:** [Issues](https://github.com/abhijatain/margin/issues/new/choose)
- **Security problems:** please don't open an issue; see [SECURITY.md](SECURITY.md)

Everyone taking part is expected to follow our [Code of Conduct](CODE_OF_CONDUCT.md).

## License

Licensed under the [GNU Affero General Public License v3.0](LICENSE). If you run a modified version as a service for others, you must share your changes under the same licence.

The "Margin" name and logo belong to the project owner and are not covered by the code licence.

## Acknowledgements

Thanks to everyone who [contributes](https://github.com/abhijatain/margin/graphs/contributors), and to the small business owners who test early versions and tell us what's wrong.
