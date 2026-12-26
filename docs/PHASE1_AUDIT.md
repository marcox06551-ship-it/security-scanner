# Phase 1 — Architecture Audit Report

Project: `marcox06551-ship-it/security-scanner` (SecureScan)
Audit date: 2026-12-26

> Note: the user asked to read an `edits` folder from the Desktop. No such folder existed at audit time. The repository was cloned from GitHub and inspected directly. No existing functionality was deleted before this audit was written.

---

## 1. Current project structure (before Phase 1)

```
security-scanner/
├── backend/
│   ├── app/
│   │   ├── api/routes/         auth.py, scans.py, assistant.py, health.py
│   │   ├── core/               config.py, logging.py, security.py,
│   │   │                       rate_limiter.py, rate_limit_middleware.py,
│   │   │                       url_validator.py
│   │   ├── database/           engine, session factory, Base
│   │   ├── models/             User, ScanRecord (both in __init__.py)
│   │   ├── schemas/            Pydantic models (all in __init__.py)
│   │   ├── security_checks/    https_checker, ssl_checker, headers_checker,
│   │   │                       cookies_checker, redirect_checker,
│   │   │                       score_calculator, recommendations, network
│   │   ├── services/           auth_service, scanner_service,
│   │   │                       scan_history_service, assistant_service
│   │   └── main.py
│   ├── tests/                  8 test files (auth/security, scan API, engine units)
│   ├── Dockerfile
│   ├── requirements.txt / requirements-dev.txt
│   └── pytest.ini
├── frontend/
│   ├── src/
│   │   ├── components/         Layout, ProtectedRoute, ScanInput, StatusBadge,
│   │   │                       ScoreRing, AssistantPanel, CollapsibleCard, auth, ui
│   │   ├── context/            AuthContext
│   │   ├── lib/                api.ts, format.ts, headers.ts, hooks.ts
│   │   ├── pages/              Landing, Login, Signup, Dashboard, ScanResult,
│   │   │                       History, Education, Profile
│   │   └── types/api.ts
│   ├── package.json, vite.config.ts, tsconfig*.json
│   ├── Dockerfile, nginx.conf
│   └── Dockerfile, nginx.conf
├── .github/workflows/deploy-pages.yml
├── index.html, main.js, styles.css, assets/, fonts/   (unrelated landing demo)
├── docker-compose.yml
├── .env.example
└── README.md
```

## 2. Existing technology stack

| Layer | Before Phase 1 |
| --- | --- |
| Frontend | React 19, TypeScript 6, Vite 8, Tailwind CSS 4 (`@tailwindcss/vite`), React Router 7, lucide-react, oxlint |
| Backend | Python 3.11+, FastAPI, Uvicorn, Pydantic v2, pydantic-settings |
| Database | SQLAlchemy 2 with SQLite (local default) and PostgreSQL 16 (Docker) |
| Migrations | None — schema created with `Base.metadata.create_all()` at startup |
| Auth | JWT access + refresh tokens (PyJWT), PBKDF2-HMAC-SHA256 password hashing |
| Background jobs | None (no Celery, no Redis) |
| HTTP engine | httpx, dnspython, cryptography, truststore, OpenAI SDK (optional) |
| Tests | Pytest (backend only), no frontend test runner |
| Deployment | Docker + Docker Compose, nginx SPA/API proxy, GitHub Pages workflow |

## 3. Existing working features

- User signup, login, token refresh, profile (`GET /api/auth/me`).
- Passive scan engine: HTTPS availability + HTTP→HTTPS redirect, TLS certificate
  inspection, six security headers, cookie attributes, redirect chain, HTTP
  metadata, mixed-content signals, transparent 0–100 score and recommendations.
- Scan endpoints: `POST /api/scan`, `POST /api/scan/save`, `GET /api/scans`,
  `GET /api/scans/stats`, `GET /api/scans/{id}`, `DELETE /api/scans/{id}`.
- Per-user scan history isolation.
- AI assistant with local knowledge engine and optional OpenAI provider.
- Rate limiting middleware (in-process sliding window) for auth, scan and assistant.
- Security headers middleware, CORS allow-list, SSRF-aware URL validator with DNS
  checks, JSON/console logging, health endpoint.
- Frontend pages: landing, login, signup, dashboard (scan input + history),
  scan result report, history, education, profile. Typed API client with token
  refresh on 401.
- Docker Compose with PostgreSQL and nginx-served frontend.

## 4. Incomplete or broken features

- **No target management**: URLs were accepted only at scan time; no persisted
  target model, no authorization boundary for what a user may scan.
- **No audit trail**: logins and other sensitive events were logged only to console.
- **No server-side logout**: the frontend only cleared local tokens; stolen or
  leaked access/refresh tokens stayed valid until expiry.
- **Logout API missing** (client-side only).
- **No migrations**: schema drift risk; production relied on `create_all()`.
- **No background job infrastructure** despite long-running scan architecture.
- **No frontend tests** and no component system (ad-hoc classes).
- **Dashboard metrics limited**: no targets, no findings, no activity feed.
- **Timestamps are naive UTC** and the frontend read them as local time
  (relative times could be off by the local timezone offset).
- Repository root contains an unrelated landing-page demo (`index.html`,
  `main.js`, `styles.css`, `assets/`, `fonts/`) that is not part of the app.
- README lists screenshots that do not exist yet.

## 5. Existing security scanning capabilities (actual, verified by reading code)

- `https_checker` — HTTPS reachability and single HTTP redirect probe.
- `ssl_checker` — TLS handshake, certificate issuer/subject/validity, expiry
  days, negotiated TLS version, weak signature hash detection (MD5/SHA1).
- `headers_checker` — CSP, HSTS, X-Frame-Options, X-Content-Type-Options,
  Referrer-Policy, Permissions-Policy with per-header heuristics.
- `cookies_checker` — Secure, HttpOnly, SameSite on observed `Set-Cookie`.
- `redirect_checker` — redirect hops, status, timing, mixed-content `http://` refs.
- `score_calculator` — transparent weighted model (total 100 points).
- `network.py` — httpx fetch with timeouts, redirect cap, body cap, politeness
  delay and HTTPS-only guard (except the deliberate HTTP redirect probe).
- All checks are passive/read-only. No exploitation or intrusive testing exists.

## 6. Security concerns found

1. **Password hashing**: PBKDF2-HMAC-SHA256 (240k iterations) instead of the
   requested Argon2id. Not broken, but below the target baseline.
2. **Logout is client-side only** — tokens cannot be revoked.
3. **URL validator tolerated DNS failures** in non-strict mode; unresolvable
   hosts were not rejected, and wildcard-DNS tricks (e.g. `169.254.169.254.nip.io`)
   were only blocked if the resolver answered. Phase 1 makes validation fail-closed
   and explicitly rejects hostnames embedding blocked IP literals.
4. **No rate limiting on any target-management endpoints** (they did not exist).
5. **No audit trail** for security-relevant events.
6. **Schema created by `create_all()`** at startup in every mode, no migration
   control or production schema workflow.
7. **Default JWT secret** silently allowed if `ENVIRONMENT=production` was set
   without overriding it.
8. Global exception handler existed; validation errors and HTTP errors returned
   mixed shapes (default FastAPI `{"detail": ...}` only).
9. Frontend stores JWTs in `localStorage` (XSS-exposed). Kept for compatibility in
   Phase 1; documented as a known limitation (httpOnly cookie migration is a
   recommended Phase 2 item).

## 7. Recommended migration strategy (applied in Phase 1)

1. Preserve the scanning engine (`security_checks/`, `scanner_service.py`,
   `assistant_service.py`) and all existing scan/assistant/history endpoints.
2. Extend the modular backend with explicit layers: `api`, `core`, `models`,
   `schemas`, `services`, `repositories`, `scanner`, `workers`, `reporting`.
3. Introduce Alembic with one guarded initial revision that is safe for both
   fresh databases and existing `create_all` databases (no data loss).
4. Switch password hashing to Argon2id with transparent legacy PBKDF2 verification
   and rehash-on-login (no forced password reset).
5. Add target management endpoints that only validate and store targets (never scan).
6. Add target scopes, audit logs and revoked-token tables with user-level isolation.
7. Add server-side logout with JWT id revocation.
8. Add Celery + Redis scaffolding (worker health task only in Phase 1).
9. Add a consistent error envelope (`detail`, `code`, `request_id`) while keeping
   `detail` as a string for existing clients.
10. Rebuild the frontend shell and Phase 1 pages on the approved dark identity
    (background `#050505`, accent `#FF3B1F`, secondary `#991B1B`, body `#A1A1AA`),
    using shadcn/ui-style components (cva + tailwind-merge + Radix Slot), Motion
    for subtle animation, Lucide icons and Vitest for unit tests.
11. Keep existing pages (`/scan`, `/history`, `/education`, `/profile`, landing)
    working inside the new layout.
12. Add target/audit/dashboard endpoints and make the dashboard read real data only.

## 8. Files that needed modification

- `backend/app/core/security.py` — Argon2id hashing + legacy PBKDF2 verification.
- `backend/app/core/url_validator.py` — stricter hostname checks, fail-closed DNS,
  embedded-IP-prefix rejection, reusable revalidation and redirect validation.
- `backend/app/core/config.py` — Redis/Celery settings, target rate limits,
  production secret validation, version bump.
- `backend/app/core/logging.py` — extra structured fields in JSON logs.
- `backend/app/core/rate_limiter.py`, `rate_limit_middleware.py` — Redis-backed
  limiter option + targets limiter.
- `backend/app/main.py` — middleware order, new routers, unified error handlers.
- `backend/app/models/__init__.py` — split into `models/*.py` modules.
- `backend/app/schemas/__init__.py` — logout request, Phase 1 re-exports, dashboard.
- `backend/app/services/auth_service.py` — repository use, rehash on login,
  token revocation, logout, payload dependency.
- `backend/app/api/routes/auth.py` — logout endpoint, audit logging.
- `backend/app/api/routes/scans.py` — unchanged logic (validated by tests).
- `backend/tests/test_security.py` — Argon2id hash prefix expectation + legacy test.
- `backend/Dockerfile` — Alembic files + migrate-then-start command.
- `docker-compose.yml` — Redis, worker service, Redis env for backend, health deps.
- `.env.example` — cleaned template with new settings (removed stray `[TEMPLATE]` line).
- `frontend/src/index.css` — approved design tokens.
- `frontend/src/App.tsx` — new routes and Motion config.
- `frontend/src/components/Layout.tsx` — sidebar + top navigation shell.
- `frontend/src/components/auth.tsx` — restyled auth shell.
- `frontend/src/context/AuthContext.tsx` — async server-side logout.
- `frontend/src/lib/api.ts` — async logout, health typing.
- `frontend/src/lib/format.ts` — UTC-safe timestamp parsing, new score colors.
- `frontend/src/pages/DashboardPage.tsx` — new dashboard view.
- `frontend/src/pages/ProfilePage.tsx` — Argon2id text.
- `frontend/src/types/api.ts` — new target/audit/dashboard types.
- `frontend/package.json`, `frontend/index.html`, `frontend/vitest.config.ts`.
- `README.md` — Phase 1 notes.

## 9. Files that can be reused (preserved)

- Entire `backend/app/security_checks/*` engine (all 8 modules).
- `backend/app/services/scanner_service.py`, `assistant_service.py`,
  `scan_history_service.py` (unchanged).
- `backend/app/api/routes/scans.py`, `assistant.py`, `health.py` (unchanged).
- `backend/app/schemas/__init__.py` scan/assistant/health models (unchanged).
- `backend/app/database/__init__.py` engine/session/Base (unchanged).
- `backend/tests/test_scan_api.py`, `test_security.py` (with Argon2id update),
  `test_url_validation.py`, `test_scan_guard.py` (new), engine tests.
- Frontend pages: Landing, Login, Signup (restyled shell), ScanResult, History,
  Education, Profile; components ScanInput, StatusBadge, ScoreRing,
  AssistantPanel, CollapsibleCard, ProtectedRoute; lib/api, lib/hooks, lib/headers.
- Frontend Docker/nginx configuration, GitHub Pages workflow, PostgreSQL service.

## 10. Files that should be retired (with reasons)

| Path | Reason | Status in Phase 1 |
| --- | --- | --- |
| `/index.html`, `/main.js`, `/styles.css`, `/assets/logo.webp`, `/fonts/GeistPixel-Circle.woff2` | Unrelated static landing demo at repo root; not served by the app or Docker. Confuses structure and attribution. | **Not deleted** (kept to avoid an unrequested destructive change). Recommended: delete in a cleanup commit. |
| `backend/app/core/rate_limiter.py` in-memory-only design | Does not work across multiple workers/containers. | Kept as fallback; Redis limiter added and enabled in Docker. |
| PBKDF2-only password hashing | Replaced by Argon2id per target stack; legacy verification retained only for existing accounts. | Superseded. |

## 11. Breaking changes and compatibility notes

- **Password hash format**: new hashes are `$argon2id$...`. Existing PBKDF2 hashes
  still verify and are upgraded on the next successful login. No reset required.
- **Logout** is now asynchronous (`POST /api/auth/logout`). Frontend `logout()`
  returns a Promise; local tokens are always cleared even if the request fails.
- **API error shape**: `detail` remains a string; `code` and `request_id` are added.
- **URL validation** is now fail-closed on DNS resolution errors. Unresolvable
  hostnames are rejected instead of being passed to the scanner.
- **Migrations**: development still bootstraps tables with `create_all`; production
  relies on `alembic upgrade head` (run automatically in the backend container).
  The initial revision is guarded and safe for existing databases.
