<!-- Title: Conventional Commit style, e.g. "feat: add CSV column mapping preview". It becomes the squash commit and the release note. -->

## What and why

<!-- What does this change, and why? One or two short paragraphs. -->

Closes #

## How it was tested

<!-- Tests added or changed, and anything you checked by hand. -->

## Screenshots

<!-- UI changes: before/after, including a 360 px-wide phone view. Delete if not relevant. -->

## Checklist

- [ ] Targets `develop` (or `main` for a hotfix)
- [ ] Tests cover each acceptance criterion / the bug is reproduced by a test first
- [ ] `make lint` and `make test` pass locally
- [ ] Stays within module boundaries; every query is scoped to one business
- [ ] Migration included and reversible (if the database changed)
- [ ] UI has loading, empty and error states, and works on a phone (if UI changed)
- [ ] Docs updated (if behaviour, setup or architecture changed)
- [ ] No secrets, `.env` files, or real customer or business data
- [ ] Commits are signed off (`git commit -s`)

## AI assistance

- [ ] A substantial part of this was written with an AI tool: <!-- which one -->
