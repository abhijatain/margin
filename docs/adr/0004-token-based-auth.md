# 0004 Token-based authentication with revocable refresh tokens

Status: Accepted
Date: 2026-12-03

## Context

Owners and staff log in on the web app now and on a mobile app later. We need:
- one login mechanism for both clients;
- immediate effect when an owner removes a staff member or a password is reset;
- protection against stolen tokens and cross-site attacks.

Server-side sessions stored in Redis (as recommended in *Zero To Production In Rust*) make revocation trivial but suit browsers better than mobile apps. Plain long-lived JWTs work everywhere but can't be revoked before they expire.

## Decision

Token-based authentication:

- **Access token:** signed JWT, valid 15 minutes, carrying user ID, business ID, role and `token_version`.
- **Refresh token:** random, valid 30 days from last use, stored only as a hash, rotated on every use. Reuse of an old refresh token revokes the whole family.
- **Instant revocation:** a per-user `token_version`, checked on every request (cached in Redis for 60 seconds and cleared on change). Removing staff, resetting a password or "log out everywhere" increments it and deletes refresh tokens.
- **Web:** tokens in `HttpOnly`, `Secure`, `SameSite=Lax` cookies with CSRF protection for data-changing requests.
- **Mobile:** the same tokens in the `Authorization` header and the phone's secure storage.
- Passwords hashed with Argon2id.

## Consequences

- One mechanism serves web and mobile; the mobile app needs no new backend work for login.
- Revocation is effectively immediate (at most 60 seconds through the cache, which is cleared on change).
- More moving parts than sessions: refresh rotation, token versions, key rotation and CSRF handling. They live only in the `accounts` module and `core/security.py` and are covered by tests, including stolen-token reuse.
- Every request does one cached version check; cost is negligible.

## Alternatives considered

- **Server-side sessions in Redis:** simplest revocation and the book's recommendation. Rejected because the mobile app would need a second mechanism later.
- **Long-lived JWT only:** simplest to build. Rejected because tokens couldn't be revoked when staff leave.
- **Third-party auth service:** less code, but an outside dependency and cost for a core feature, and data leaves India. Can be reconsidered later.
