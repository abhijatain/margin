# Security policy

Margin stores business records and customer contact details for small businesses. We take security reports seriously and thank everyone who reports responsibly.

## Supported versions

| Version | Supported |
|---|---|
| Latest release | Yes |
| `develop` branch | Yes (fixed before the next release) |
| Older releases | No; please upgrade |

Before v1.0, only the latest 0.x release receives fixes.

## Reporting a vulnerability

**Please don't open a public issue, discussion or pull request for security problems.**

Report privately through GitHub: go to the **Security** tab → **Report a vulnerability** ([direct link](https://github.com/abhijatain/margin/security/advisories/new)). If you can't use GitHub, email **security@YOUR-DOMAIN**.

Please include:
- what the problem is and where (file, endpoint or screen)
- steps to reproduce, or a proof of concept
- the impact you think it has (e.g. "a staff user can read another business's sales")
- any suggested fix

## What happens next

| Step | Target time |
|---|---|
| We confirm we received your report | 3 working days |
| We confirm whether it's a vulnerability and its severity | 10 working days |
| Fix released for critical and high severity | 30 days |
| Fix released for medium and low severity | Next planned release |

We'll keep you updated, agree on a disclosure date with you, and credit you in the security advisory unless you prefer not to be named.

## In scope

- Access to another business's data (the most serious kind)
- Authentication and authorisation problems: account takeover, privilege escalation, staff seeing data they shouldn't
- Injection, cross-site scripting, cross-site request forgery
- Leaks of personal data, secrets or tokens through the API, logs or error messages
- Ways to make the AI consultant reveal another business's data or act outside the owner's permissions
- Vulnerable dependencies with a realistic path to exploitation

## Out of scope

- Reports from automated scanners without a demonstrated impact
- Missing security headers or best-practice suggestions without a concrete exploit
- Denial of service through volume (rate limits are tuned per deployment)
- Problems in self-hosted instances caused by their own configuration
- Social engineering of maintainers or users
- The AI giving a poor business suggestion (please report that as a normal bug)

## Safe harbour

If you act in good faith we will not take legal action against you or ask anyone else to. Acting in good faith means you:
- follow this policy
- avoid privacy violations, data destruction and service disruption
- use only test accounts or your own self-hosted instance
- stop and report as soon as you find access to real data

Never access, change or keep data that isn't yours.

## For self-hosters

- Keep your instance on the latest release.
- Never expose Postgres or Redis to the internet.
- Keep `.env` private and rotate keys if it leaks.
- Turn on backups (see [docs/deploy.md](docs/deploy.md)).

Security advisories are published in the repository's Security tab.
