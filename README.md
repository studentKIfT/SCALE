# SCALE

SCALE is an AI-powered assistant for SPICE netlist analysis. It combines a RAG knowledge base, multiple LLM providers, and a SPICE validation pipeline into a single web application. Users upload documents to a personal knowledge base, run chat sessions against circuit netlists, and receive annotated schematics as output artifacts.


## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (includes Compose v2)
- At least **15 GB of free disk space** (images)
- At least **8 GB of RAM** recommended

For local development without Docker, additionally:

- Python 3.11
- Node.js 20 + npm
- PostgreSQL 16
- ngspice (for SPICE validation)

---

## Quick Start (Docker)

### 1. Copy and fill the environment file

```bash
cp .env.example .env
```

Open `.env` and fill in at minimum:

| Variable | Description |
|---|---|
| `POSTGRES_PASSWORD` | Strong database password |
| `JWT_SECRET_KEY` | Random secret — `openssl rand -hex 32` |
| `FLASK_SECRET_KEY` | Random secret — `openssl rand -hex 32` |
| `DEFAULT_ADMIN_USERNAME` | First admin account username |
| `DEFAULT_ADMIN_EMAIL` | First admin account email |
| `DEFAULT_ADMIN_PASSWORD` | First admin account password |
| `FRONTEND_URL` | Public URL of your app, e.g. `http://your-server-ip` |


### 2. Build and start all services

```bash
docker compose up --build
```

Add `-d` to run in the background:

```bash
docker compose up --build -d
```

The first start takes longer because:
- Docker builds the backend and frontend images
- Flyway applies all database migrations
- Ollama downloads its models in the background, wait approx. 10 minutes before the download of all 3 modells successfully finishes.
   Reload page to see the accessible models

### 3. Access the application

| URL | What |
|---|---|
| `http://localhost` | Web application (main entry point) |
| `http://localhost/api/docs` | Swagger / OpenAPI UI (through nginx) |
| `http://localhost:5001/api/docs` | Swagger / OpenAPI UI (direct backend access) |
| `http://localhost:5001` | Backend REST API (direct) |
| `http://localhost:11434` | Ollama API (direct) |

### 4. Stop

```bash
docker compose down
```

To also delete all persistent data (database, models, ChromaDB):

```bash
docker compose down -v
```

---

## Environment File Reference

Copy `.env.example` to `.env` and fill in the values below. The file is **never committed**.

### Database

| Variable | Description |
|---|---|
| `POSTGRES_DB` | Database name — leave as `scale_db` |
| `POSTGRES_USER` | Database user — leave as `scale_user` |
| `POSTGRES_PASSWORD` | **Required.** Set a strong password |

### Ports

| Variable | Default | Description |
|---|---|---|
| `POSTGRES_PORT` | `5434` | Host port mapped to PostgreSQL |
| `FRONTEND_PORT` | `80` | Host port for the web UI |

### Secrets

Generate both values with `openssl rand -hex 32`.

| Variable | Description |
|---|---|
| `JWT_SECRET_KEY` | **Required.** Signs authentication tokens |
| `FLASK_SECRET_KEY` | **Required.** Signs Flask sessions |

### Default Admin Account

Created automatically on first startup.

| Variable | Description |
|---|---|
| `DEFAULT_ADMIN_USERNAME` | **Required.** Admin username |
| `DEFAULT_ADMIN_EMAIL` | **Required.** Admin email |
| `DEFAULT_ADMIN_PASSWORD` | **Required.** Admin password |

### Mail (optional)

Required for email verification and password reset links.

| Variable | Description |
|---|---|
| `MAIL_SERVER` | SMTP server — leave `smtp.gmail.com` |
| `MAIL_PORT` | SMTP port — `587` for TLS |
| `MAIL_USE_TLS` | `true` for Gmail |
| `MAIL_USERNAME` | Gmail address emails are sent from |
| `MAIL_PASSWORD` | Gmail App Password (not your login password — generate at [myaccount.google.com](https://myaccount.google.com) → Security → App Passwords) |
| `FRONTEND_URL` | Public URL of your app, e.g. `http://your-server-ip` — used in reset/verify email links |

### RAG Settings

Safe to leave at defaults.

| Variable | Default | Description |
|---|---|---|
| `CHROMA_PERSIST_DIR` | `./chroma_data` | ChromaDB storage path (handled by Docker volume) |
| `CHUNK_SIZE` | `1000` | Text chunk size for RAG indexing |
| `OVERLAP` | `150` | Chunk overlap |
| `ANONYMIZED_TELEMETRY` | `false` | Leave as per default. Disables ChromaDB telemetry |
| `HF_TOKEN` | *(empty)* | Leave as set per default. Optional HuggingFace token — only needed for private or rate-limited models |

---

## Local Development (without Docker)

### Backend

1. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   ```

2. Install Python dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Start a PostgreSQL instance (Docker is easiest):

   ```bash
   docker compose up -d db flyway
   ```

4. Set `DATABASE_URL` and other variables in `.env`, then run:

   ```bash
   python run.py
   ```

### Frontend

The client has **no separate `.env` file**. During local development, Vite proxies all API calls (`/auth`, `/sessions`, `/users`, `/kb`, `/files`, `/artifacts`) to `http://localhost:5000` automatically via `vite.config.ts`.

```bash
cd client
npm install
npm run dev
```

The dev server starts on `https://localhost:5173` (HTTPS via `@vitejs/plugin-basic-ssl`).

> Make sure the backend is running on port `5000` before opening the frontend.

---

## Running Tests

Tests use [pytest](https://docs.pytest.org/) and are located in the `tests/` directory.

### Setup

Install test dependencies (included in `requirements.txt`):

```bash
pip install -r requirements.txt
```

### Run all tests

```bash
pytest




## Project Structure


SCALE/
├── client/                  # React + TypeScript frontend (Vite)
│   ├── src/
│   │   ├── api/             # Raw API call wrappers
│   │   ├── components/      # Shared UI components
│   │   ├── mvc/             # Controllers, models, views
│   │   └── services/        # Business logic / service layer
│   ├── Dockerfile           # Multi-stage build: Node builder → Nginx runtime
│   └── nginx.conf           # SPA routing + API reverse proxy config
├── db/
│   └── migrations/          # Flyway SQL migration files (V1__, V2__, …)
├── src/
│   ├── config.py            # App-wide configuration (env vars, defaults)
│   ├── llm_services/        # LLM provider integrations (OpenAI, Anthropic, Gemini, Ollama) + RAG
│   ├── orchestrator/        # Flask API, database layer, auth, maintenance tasks
│   ├── service_manager/     # High-level service orchestration
│   ├── validation/          # SPICE netlist validation via ngspice
│   └── visualization/       # Schematic rendering (Schemdraw + ELK layout engine)
├── tests/                   # Pytest test suite
│   ├── llm_test/
│   ├── rag_test/
│   ├── validation_test/
│   └── visualization_test/
├── data/
│   ├── artifacts/           # Generated schematic files (SVG, PNG, PDF)
│   └── knowledgebase/       # Uploaded RAG documents
├── Dockerfile               # Backend image (Python 3.11-slim + ngspice + Node)
├── docker-compose.yml       # Full stack definition
├── requirements.txt         # Python dependencies
├── run.py                   # Backend entry point (local dev)
└── .env.example             # Template for the required .env file
```
