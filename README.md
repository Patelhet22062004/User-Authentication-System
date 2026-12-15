# Full Stack User Authentication System

Full stack user authentication system built with Next.js (App Router, TypeScript, Zustand, React Hook Form + Zod), FastAPI (Python), and PostgreSQL (SQLAlchemy + Alembic).

## Core Features
- **User Registration**: Name, unique normalized email, password validation, and Argon2id password hashing (`pwdlib[argon2]`).
- **User Login**: Email and password authentication returning a short-lived JWT access token (15 min) and a refresh token (7 days), stored in `httpOnly` cookies (`SameSite=Lax`).
- **Token Refresh**: `POST /api/auth/refresh` validates the SHA-256 hash of the refresh token in PostgreSQL, revokes the old token, and issues a new token pair.
- **Logout**: `POST /api/auth/logout` revokes the refresh token in PostgreSQL and clears authentication cookies.
- **Protected Frontend Routes**: `/dashboard` and `/profile` require an authenticated session and redirect unauthenticated users to `/login`.
- **User Profile Page**: `/profile` displays the logged-in user's name, email, and account creation date.

## Architecture & Decisions

1. **Layered Backend (`backend/app/`)**:
   - `api/auth.py` and `api/deps.py`: HTTP routes, cookie handling, and `get_current_user` dependency.
   - `services/auth_service.py`: Business logic and SQLAlchemy database operations.
   - `models/` and `schemas/`: SQLAlchemy models (`users`, `refresh_tokens`) separated from Pydantic API schemas.
   - `core/`: Settings (`pydantic-settings`) and Argon2id/JWT/SHA-256 helpers.
   - `main.py`: Global exception handlers so every error returns the same shape: `{"error": {"code": "...", "message": "..."}}`.

2. **Next.js App Router, `proxy.ts`, and `httpOnly` Cookies (`frontend/src/`)**:
   - **App Router**: Chosen over Pages Router for nested layouts, clean route organization (`/login`, `/register`, `/dashboard`, `/profile`), and Next.js 16 `src/proxy.ts` route protection.
   - **Same-Origin Cookies**: `src/app/api/[...path]/route.ts` forwards `/api/*` requests to `BACKEND_INTERNAL_URL` at runtime so `httpOnly` cookies stay same-origin in both local and Docker setups.
   - **Route Protection**: `src/proxy.ts` verifies the `access_token` JWT using `jose` before protected pages render, and `ProtectedLayout` verifies the session client-side.
   - **Global State**: Zustand (`src/stores/auth-store.ts`) stores only non-sensitive user profile state. Tokens are never stored in `localStorage`.
   - **Transparent Refresh**: `src/lib/api.ts` retries once after calling `/api/auth/refresh` when a request returns `401`.

3. **Database-Backed Refresh Tokens**:
   - Refresh tokens are random opaque strings whose SHA-256 hashes are saved in `refresh_tokens` with `expires_at` and `revoked_at` so sessions can be invalidated on logout.

## Project Structure

```text
.
├── backend/
│   ├── alembic/                  # Alembic migrations (users, refresh_tokens)
│   ├── app/
│   │   ├── api/                  # FastAPI routes and auth dependency
│   │   ├── core/                 # Settings, security helpers, AppError
│   │   ├── db/                   # SQLAlchemy base and session
│   │   ├── models/               # User and RefreshToken models
│   │   ├── schemas/              # Pydantic request/response schemas
│   │   ├── services/             # AuthService
│   │   └── main.py               # FastAPI app, CORS, and global error handlers
│   ├── sql/schema.sql            # PostgreSQL DDL matching Alembic migration
│   └── tests/                    # Pytest integration tests
├── frontend/
│   └── src/
│       ├── app/                  # /, /login, /register, /dashboard, /profile, /api proxy
│       ├── components/           # ProtectedLayout (navbar + session guard)
│       ├── lib/                  # apiFetch, Zod schemas, TypeScript types
│       ├── stores/               # Zustand auth store
│       └── proxy.ts              # Next.js 16 route protection
└── docker-compose.yml
```

## Quick Start

### Option 1: Docker Compose

1. Copy the root environment file:
   ```bash
   cp .env.example .env
   ```
2. Start PostgreSQL, backend (runs `alembic upgrade head` automatically), and frontend:
   ```bash
   docker compose up --build
   ```
3. Open:
   - Frontend: http://localhost:3000
   - Swagger UI: http://localhost:8000/docs

### Option 2: Run Locally Without Docker

#### Prerequisites
- Python 3.12+
- Node.js 20+
- PostgreSQL 15+

#### 1. Database Setup
Create the `auth_db` database:
```bash
createdb auth_db
```
Schema can be applied with Alembic below or via `psql -d auth_db -f backend/sql/schema.sql`.

#### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```
Update `backend/.env` with your `DATABASE_URL` and a 32+ character `JWT_SECRET_KEY`, then run migrations and start FastAPI:
```bash
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

#### 3. Frontend Setup
```bash
cd frontend
npm install
cp .env.example .env.local
```
Set `JWT_SECRET_KEY` in `frontend/.env.local` to match `backend/.env`, then start Next.js:
```bash
npm run dev
```
Open http://localhost:3000.

## Environment Variables

### Backend (`backend/.env`)
| Variable | Description | Example / Default |
|---|---|---|
| `DATABASE_URL` | PostgreSQL SQLAlchemy URL | `postgresql+psycopg://postgres:postgres@localhost:5432/auth_db` |
| `JWT_SECRET_KEY` | JWT signing key (min 32 chars) | Random 32+ char string |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime | `15` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime | `7` |
| `COOKIE_SECURE` | Send cookies over HTTPS only | `false` (dev), `true` (prod) |
| `COOKIE_SAMESITE` | Cookie SameSite policy | `lax` |
| `CORS_ORIGINS` | Allowed CORS origins | `["http://localhost:3000"]` |

### Frontend (`frontend/.env.local`)
| Variable | Description | Default |
|---|---|---|
| `BACKEND_INTERNAL_URL` | Backend URL for `/api/*` proxy | `http://127.0.0.1:8000` |
| `JWT_SECRET_KEY` | Must match backend `JWT_SECRET_KEY` | *(required)* |

## Testing & Linting

```bash
# Backend
cd backend
pytest -v
ruff check .

# Frontend
cd frontend
npm run lint
npm run build
```

## API Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/auth/register` | Public | Register a new user (`201`) |
| `POST` | `/api/auth/login` | Public | Login and set `httpOnly` JWT cookies (`200`, `401`) |
| `POST` | `/api/auth/refresh` | Refresh Cookie / Body | Issue a new access + refresh token pair (`200`, `401`) |
| `POST` | `/api/auth/logout` | Optional | Revoke refresh token and clear cookies (`200`) |
| `GET` | `/api/auth/me` | Authenticated | Get logged-in user details (`200`, `401`) |
