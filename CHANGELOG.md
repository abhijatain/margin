# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses [Semantic Versioning](https://semver.org/). Detailed notes for each release, generated from pull request titles, are on the [releases page](https://github.com/abhijatain/margin/releases).

## [Unreleased]

### Added
- Project named **Margin**, licensed under AGPLv3.
- Project documentation: architecture, decision records (ADR 0004 token-based login, ADR 0005 Claude plans, code calculates, ADR 0006 data versioning and lineage) and agent instructions.
- Backend skeleton: FastAPI app with layered settings, structured logging, request IDs, one error format and `GET /api/health`.
- Database: Postgres via SQLAlchemy 2 (async) and psycopg 3, one transaction per request, Alembic migrations with a baseline, Postgres check in `/api/health`, tests against a real database.
- CI on every pull request: formatting, lint, mypy, Pyright, tests with an 80% coverage floor, dependency audit, PR title and sign-off checks. Dependabot for Python packages and GitHub Actions.
- Community files: contributing guide, security policy, support, governance, issue and pull request templates.
