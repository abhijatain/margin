# Margin web app

The browser app for Margin: Next.js (App Router), TypeScript, Tailwind CSS.
It renders pages on the server and calls the backend API from there, so the browser
never talks to the API directly and no API URL or secret ends up in browser code.

## Run it locally

You need **Node.js 24** (see `.nvmrc`) and **pnpm**.

```bash
cd web
corepack enable pnpm     # or: npm install -g pnpm@12
pnpm install
pnpm dev                 # http://localhost:3000
```

Start the backend too (see `backend/README.md`) and open http://localhost:3000/status.
The status page says "Not reachable" when the backend isn't running; that's expected.

If the API isn't on `http://localhost:8000`, set its address:

```bash
export MARGIN_API_URL=http://localhost:8001
```

## Commands

| Command                             | What it does                           |
| ----------------------------------- | -------------------------------------- |
| `pnpm dev`                          | Dev server with hot reload             |
| `pnpm test` / `pnpm test:watch`     | Unit and component tests (Vitest)      |
| `pnpm coverage`                     | Tests with coverage; fails under 80%   |
| `pnpm lint`                         | ESLint; any warning fails              |
| `pnpm typecheck`                    | TypeScript, strict                     |
| `pnpm format` / `pnpm format:check` | Prettier (also sorts Tailwind classes) |
| `pnpm build` / `pnpm start`         | Production build and server            |

CI runs `format:check`, `lint`, `typecheck`, `coverage`, `build` and `pnpm audit --prod`.

## Folders

```
app/                  routes only; pages put features together and hold no logic
features/<module>/    UI, data loading and tests for one backend module (e.g. status/)
components/           shared UI: Button, Card, Pill … built from the design tokens
lib/                  shared helpers: config (server settings), cn (class names)
lib/design/tokens.css the theme: every colour, font, radius and shadow (the only place they are set)
test/                 test setup and the theme guard (theme.test.ts)
```

Rules (from `docs/architecture.md` section 10, enforced by ESLint where possible):

- `components/` and `lib/` never import from `features/`.
- A feature never imports from another feature.
- Code that must stay on the server (config, API calls) starts with `import "server-only"`;
  the build fails if a browser component imports it.

## Theme (one file)

Everything visual is set in **`lib/design/tokens.css`**: colours, fonts, corner radius and
the jelly shadow. Change a value there and the whole app follows; no other file needs editing.

- Names describe the job, not the look: `bg-page`, `bg-surface`, `text-ink-soft`,
  `bg-primary`, `bg-good`, `bg-warning`, `bg-info`, `bg-neutral`. Changing the page colour
  from cream to white doesn't rename anything.
- Tailwind's built-in colours and fonts (`bg-red-500`, `font-serif`) are switched off, so
  only theme values can be used.
- `test/theme.test.ts` fails if any other file hard-codes a colour, loads a font or uses an
  inline style. Fix it by adding a token, not an exception.
- Fonts are self-hosted from npm and imported in the same file, so pages never call Google.

Meanings are fixed: **good** = done or healthy, **warning** = needs attention,
**primary** = brand and main actions, **info** = information, **neutral** = quiet. Use the
meaning (`<Pill tone="good">`) and always say the same thing in text, so colour is never the
only signal.

## Settings

| Variable         | Default                 | Used for                                                         |
| ---------------- | ----------------------- | ---------------------------------------------------------------- |
| `MARGIN_API_URL` | `http://localhost:8000` | Where the web server finds the API (`http://api:8000` in Docker) |

Settings are read when a request comes in, not at build time, so one Docker image works
everywhere. Never put secrets in `NEXT_PUBLIC_*` variables: those are copied into browser code.

## Version pins

- **ESLint stays on 9.** Next's lint presets include plugins (React, import, jsx-a11y) that
  don't support ESLint 10 yet. Move when `eslint-config-next` does.
- **TypeScript stays on 6.0.** `typescript-eslint` supports up to 6.0; TypeScript 7 (the new
  native compiler) isn't supported by it or by Next yet.

Dependabot skips those updates (see `.github/dependabot.yml`).
