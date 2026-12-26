# SecureScan

**Web Application Security Assessment Platform**

> **Phase 1 foundation is in place**: user auth (Argon2id), server-side logout,
> target management with strict SSRF-aware URL validation, target scopes, audit
> logs, Alembic migrations, Celery + Redis scaffolding, a new dark dashboard
> (React + Vite + TypeScript + Tailwind, shadcn/ui-style components, Motion,
> Lucide) and Vitest. See [`docs/PHASE1_AUDIT.md`](docs/PHASE1_AUDIT.md) and
> [`docs/PHASE1_REPORT.md`](docs/PHASE1_REPORT.md).

SecureScan is a defensive website security checker. Enter a URL you own or are authorized to test, and it runs a set of **safe, passive, non-intrusive checks** — HTTPS and TLS certificate health, security headers, cookie attributes, redirects and response timing — then returns a transparent 0–100 security score with prioritized, plain-language recommendations and an AI assistant that explains every concept.

> ⚠️ **Only scan websites you own or have permission to test.** SecureScan performs read-only checks (a handful of unauthenticated `GET` requests, exactly like a browser visit). It never performs exploitation, brute forcing, credential attacks, or intrusive testing of any kind.

---

## Features

| Area | What it does |
| --- | --- |
| 🔎 **URL Scanner** | Clean landing page with URL input, scan animation and responsible-use disclaimer |
| 🔒 **HTTPS check** | HTTPS availability, HTTP→HTTPS redirect verification, TLS certificate issuer/expiry/version |
| 🛡️ **Security headers** | Grades `Content-Security-Policy`, `Strict-Transport-Security`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy` with per-header heuristics |
| 🍪 **Cookie audit** | `Secure`, `HttpOnly`, `SameSite` attributes on every observed `Set-Cookie` |
| 🔀 **HTTP analysis** | Status codes, redirect chain, response time, server headers |
| 📊 **Transparent score** | Published weighted model (see below) — every point is explainable |
| 📈 **Dashboard** | Overall score, per-check summaries, recommendations, scan timestamp |
| 🤖 **AI assistant** | Explains headers, cookie flags, attacks and the score in simple language (local knowledge engine by default, optional OpenAI backend) |
| 🗂️ **Scan history** | Searchable, per-user history with detail view and deletion |
| 🔐 **Authentication** | JWT access/refresh tokens, PBKDF2-hashed passwords, protected routes |
| 🎨 **Modern dark UI** | React + Tailwind, responsive, accessible (icons + text + color, never color alone) |

### Scoring model (fully transparent)

```
HTTPS availability + HTTP→HTTPS redirect   20 pts
TLS certificate health                     15 pts
Content-Security-Policy                    12 pts
Strict-Transport-Security                  10 pts
X-Frame-Options                             7 pts
X-Content-Type-Options                      7 pts
Referrer-Policy                             7 pts
Permissions-Policy                          7 pts
Cookie security (aggregate)                15 pts
------------------------------------------------
Total                                     100 pts
```

Per-check credit: `PASS` = 100% · `INFO` = 85% · `WARNING` = 40% · `MISSING`/`FAIL` = 0% · `ERROR` = 15%.

Rating bands: **90–100 Excellent · 75–89 Good · 50–74 Needs Improvement · 0–49 High Risk**.

> The score measures *configuration hygiene visible to an anonymous outside visitor*. It is not a guarantee that a site is secure, and a low score is not proof of compromise.

## Screenshots

> Add screenshots here after your first run:
> - `docs/screenshots/landing.png` — landing page with scan input
> - `docs/screenshots/dashboard.png` — dashboard with score and history
> - `docs/screenshots/report.png` — scan report with per-check results
> - `docs/screenshots/assistant.png` — AI assistant explaining CSP

## Architecture

```
                ┌──────────────┐
                │    User      │
                └──────┬───────┘
                       ▼
        ┌──────────────────────────────┐
        │  React Frontend (Vite/TS/    │
        │  Tailwind)  ── nginx in prod │
        └──────────────┬───────────────┘
                       │  REST / JSON (JWT bearer)
                       ▼
        ┌──────────────────────────────┐
        │       FastAPI Backend        │
        │  rate limiting · CORS · JWT  │
        └──────────────┬───────────────┘
                       ▼
        ┌──────────────────────────────┐
        │    Security Check Engine     │
        │  (safe, passive, bounded)    │
        └──┬─────┬─────┬─────┬────────┘
           ▼     ▼     ▼     ▼
     ┌───────┐┌───────┐┌────────┐┌─────────┐
     │ HTTPS ││Header ││ Cookie ││ SSL/TLS │
     │Checker││Checker││ Checker││ Checker │
     └───┬───┘└───┬───┘└───┬────┘└────┬────┘
         └────────┴────┬───┴──────────┘
                       ▼
             ┌──────────────────┐
             │ Score Calculator │  → recommendations
             └────────┬─────────┘
                      ▼
        ┌──────────────────────────┐
        │  PostgreSQL (SQLite dev) │
        │   users · scan records   │
        └──────────────────────────┘
```

**Engine safety rails** (all in `backend/app/security_checks/network.py` and `core/url_validator.py`):

- URL allow-policy: only `http`/`https`, only ports 80/443, no embedded credentials
- SSRF protection: literal and DNS-resolved IPs must be public unicast (blocks loopback, RFC1918, link-local 169.254.x — including cloud metadata endpoints — CGNAT, multicast, reserved ranges; IPv4-mapped IPv6 handled)
- Request timeouts (connect + read), redirect cap, response body cap
- Politeness delay between engine requests; HTTPS-only enforced at the engine layer except the single deliberate HTTP redirect probe
- Per-route-group sliding-window rate limiting; never raises raw network errors to clients

## Tech Stack

**Frontend:** React 19, TypeScript, Vite, Tailwind CSS v4, shadcn/ui-style components (cva, tailwind-merge, Radix Slot), Motion, lucide-react, React Router, Vitest
**Backend:** Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, httpx, dnspython, cryptography/truststore, PyJWT, Argon2id (argon2-cffi)
**Database:** PostgreSQL 16 (Docker) · SQLite (local development)
**Background jobs:** Celery + Redis (worker scaffold in Phase 1)
**Auth:** JWT (access + refresh), Argon2id password hashing, server-side logout revocation
**Infra:** Docker + Docker Compose, nginx (SPA + API reverse proxy)
**Tests:** Pytest (backend) + Vitest (frontend)

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/routes/        # auth, scans, assistant, health routers
│   │   ├── core/              # config, logging, security (JWT/PBKDF2),
│   │   │                      # rate limiting, URL validation / SSRF
│   │   ├── database/          # engine, sessions, base
│   │   ├── models/            # User, ScanRecord (SQLAlchemy)
│   │   ├── schemas/           # Pydantic request/response models
│   │   ├── security_checks/   # the engine:
│   │   │                      #   https_checker.py · headers_checker.py
│   │   │                      #   cookies_checker.py · redirect_checker.py
│   │   │                      #   ssl_checker.py · score_calculator.py
│   │   │                      #   network.py · recommendations.py
│   │   ├── services/          # scanner, auth, history, assistant services
│   │   └── main.py            # FastAPI app factory
│   ├── tests/                 # 124 pytest tests (unit + API)
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/        # Layout, StatusBadge, ScoreRing, ScanInput,
│   │   │                      # AssistantPanel, ProtectedRoute
│   │   ├── context/           # AuthContext
│   │   ├── lib/               # typed API client, formatters
│   │   ├── pages/             # Landing, Login, Signup, Dashboard,
│   │   │                      # ScanResult, History, Education, Profile
│   │   └── types/api.ts       # types mirroring the backend schemas
│   ├── nginx.conf
│   └── Dockerfile
├── docker-compose.yml
└── .env.example
```

## Installation

**Prerequisites:** Python 3.11+, Node 20+, (optional) Docker Desktop for the containerized stack.

```bash
git clone <your-repo-url> securescan
cd securescan

# Backend virtualenv
cd backend
python -m venv .venv
# Windows:  .venv\Scripts\python -m pip install -r requirements-dev.txt
# macOS/Linux:
source .venv/bin/activate && pip install -r requirements-dev.txt

# Frontend dependencies
cd ../frontend
npm install
```

## Environment Variables

Copy the template and adjust:

```bash
cp .env.example .env
```

| Variable | Purpose | Default |
| --- | --- | --- |
| `ENVIRONMENT` | `development` / `production` / `testing` | `development` |
| `DATABASE_URL` | SQLAlchemy URL (`sqlite:///...` or `postgresql://...`) | SQLite file |
| `JWT_SECRET_KEY` | **Required in production.** Generate: `python -c "import secrets; print(secrets.token_urlsafe(48))"` | dev placeholder |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime | `30` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime | `14` |
| `CORS_ORIGINS` | Comma-separated allowed origins | localhost:5173,3000 |
| `TRUST_PROXY_HEADERS` | Honor `X-Forwarded-For` (only behind your own proxy) | `false` |
| `SCAN_*` | Timeouts, redirect cap, DNS resolver for SSRF-safe resolution | see `.env.example` |
| `RATE_LIMIT_*` | Per-group request budgets and windows | see `.env.example` |
| `AI_PROVIDER` | `local` (built-in knowledge engine) or `openai` | `local` |
| `OPENAI_API_KEY` | Only needed for `AI_PROVIDER=openai` | empty |

`.env` is git-ignored — never commit real secrets.

## Run Locally (development)

Terminal 1 — backend (http://localhost:8000, docs at `/docs`):

```bash
cd backend
# Windows PowerShell:  .venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
# macOS/Linux:
.venv/bin/python -m uvicorn app.main:app --reload --port 8000
```

Terminal 2 — frontend (http://localhost:5173, proxies `/api` to :8000):

```bash
cd frontend
npm run dev
```

Run the test suites:

```bash
cd backend
.venv/bin/python -m pytest tests -v

cd ../frontend
npm test
```

Database migrations (Alembic; production runs this automatically in the container):

```bash
cd backend
.venv/bin/python -m alembic upgrade head
```

## Docker Setup

```bash
cp .env.example .env          # set POSTGRES_PASSWORD and JWT_SECRET_KEY first!
docker compose up --build     # then open http://localhost:8080
```

- `frontend` — nginx serving the built SPA, proxying `/api` → `backend:8000`
- `backend` — uvicorn/FastAPI (non-root user, no-new-privileges)
- `db` — PostgreSQL 16 with a health check and named volume
- `redis` — Redis 7 for Celery and shared rate limiting
- `worker` — Celery worker (Phase 1: healthcheck task scaffold)

Stop with `Ctrl+C`, then `docker compose down` (add `-v` to wipe the database volume).

## API Documentation

Interactive docs are generated automatically: **`/docs`** (Swagger UI) and **`/redoc`** once the backend is running.

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/api/health` | — | Liveness + database check |
| `POST` | `/api/auth/signup` | — | Register (`{email, password, full_name?}`) |
| `POST` | `/api/auth/login` | — | Get JWT pair (`{email, password}`) |
| `POST` | `/api/auth/refresh` | — | Exchange refresh token |
| `POST` | `/api/auth/logout` | Bearer | Revoke access + refresh tokens |
| `GET` | `/api/auth/me` | Bearer | Current profile |
| `POST` | `/api/targets` | Bearer | Register a target (validation only, never scans) |
| `GET` | `/api/targets?search=&offset=&limit=` | Bearer | List/search own targets |
| `GET` | `/api/targets/{id}` | Bearer | View one own target |
| `DELETE` | `/api/targets/{id}` | Bearer | Delete one own target |
| `GET` | `/api/dashboard/stats` | Bearer | Real dashboard metrics |
| `GET` | `/api/audit-logs` | Bearer | Own audit activity |
| `POST` | `/api/scan` | Bearer | Run a scan: `{"url": "https://example.com"}` |
| `POST` | `/api/scan/save` | Bearer | Run a scan and save to history |
| `GET` | `/api/scans?search=&offset=&limit=` | Bearer | List/search history |
| `GET` | `/api/scans/stats` | Bearer | Aggregate stats |
| `GET` | `/api/scans/{id}` | Bearer | Full stored report |
| `DELETE` | `/api/scans/{id}` | Bearer | Delete a scan record |
| `POST` | `/api/assistant/ask` | Bearer | Ask the AI assistant |

Example scan request/response (abridged):

```json
POST /api/scan
{"url": "https://example.com"}

{
  "url": "https://example.com",
  "hostname": "example.com",
  "security_score": 78,
  "rating": "Good",
  "https":   { "status": "PASS", "http_to_https_redirect": true, "...": "..." },
  "ssl_tls": { "status": "PASS", "issuer": "…", "days_until_expiry": 55 },
  "headers": { "status": "WARNING", "checks": [ { "header": "content-security-policy", "status": "MISSING", "recommendation": "Consider adding a Content Security Policy…" } ] },
  "cookies": { "status": "PASS", "secure": "PASS", "http_only": "PASS", "same_site": "PASS" },
  "recommendations": [ { "priority": "high", "title": "Add or fix the content-security-policy header", "...": "..." } ],
  "scan_time": "2026-09-17T12:00:00+00:00"
}
```

## Security Disclaimer

- SecureScan is a **defensive configuration checker**. It sends a small number of polite, unauthenticated, read-only requests and inspects the responses. It does **not** perform intrusion, exploitation, brute forcing, credential attacks, port scanning, denial-of-service, or any intrusive testing.
- **You are responsible** for ensuring you have permission to scan any target you enter. Only scan sites you own or are authorized to test.
- Results reflect only what an anonymous external visitor can observe. They are **not** evidence that a website is secure (or insecure) overall — application vulnerabilities, patch levels and server-side controls are out of scope.
- If you operate SecureScan publicly: set a strong `JWT_SECRET_KEY`, use HTTPS at your ingress, enable `TRUST_PROXY_HEADERS` only behind a trusted proxy, and keep rate limits enabled.

## Future Features

- Scheduled re-scans with score-over-time charts and diffing between runs
- Email/notification alerts when a score drops or a certificate nears expiry
- Subdomain and multi-page header coverage (with per-site permission tracking)
- CSP report-collection endpoint and report-only policy evaluation
- Subresource Integrity (`integrity=`) and `Cross-Origin-*` header checks
- Alternative AI providers (self-hosted LLMs) with streaming answers
- PDF/CSV report export and shareable read-only report links
- Per-organization workspaces, roles and scan API tokens

## Contributing

1. Fork and create a feature branch (`git checkout -b feature/amazing-feature`)
2. Backend changes: add/adjust pytest coverage (`backend/tests/`) and run `pytest`
3. Frontend changes: keep `npm run build` (typecheck) clean
4. Follow the existing architecture: one concern per module, typed edges, no secrets in code
5. Open a Pull Request describing the *why* of the change

Security issue? Please don't open a public PR for it — open a private security advisory instead.

---

Built with ❤️ for defenders. Scan responsibly.
