# Build Prompt for opencode

Copy everything below into opencode as your task.

---

## Project

Build **"AI Assignment Submission Manager using MCP"** — a backend system for university teaching assistants that tracks assignment submissions, detects missing students, sends Telegram reminders, and lets professors query status in natural language via an AI agent using MCP tools.

No web dashboard. No frontend. This is a backend/agent/MCP project only.

## Environment

- OS: Omarchy (Arch-based)
- Runtime: Python 3.11+
- LLM: accessed via **OpenRouter** (OpenAI-compatible API). Read the key from env var `OPENROUTER_API_KEY`, base URL `https://openrouter.ai/api/v1`. Use model `openai/gpt-4o` as default but make it configurable via `.env` (`OPENROUTER_MODEL`).
- Containerization: Docker + Docker Compose for Postgres and all three MCP servers.
- MCP: use the official Python MCP SDK / FastMCP for building each server.

## Repository

Initialize git, and set the remote to:
`https://github.com/swalmi/assignments-management-ai-agent.git`

At the end: stage all files, commit with a clear message, and push to `main` on that remote. If `main` doesn't exist yet on the remote, create and push it. Ask me for git credentials/auth if push fails due to auth — do not hardcode any token.

## Secrets handling (important)

- Create a `.env.example` file listing all required env vars with placeholder values (no real secrets).
- Create a real `.env` file locally (for my own dev use) — but add `.env` to `.gitignore` so it is NEVER committed.
- All code reads secrets via environment variables (e.g. `os.environ["OPENROUTER_API_KEY"]`), never hardcoded.
- Required env vars: `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `TELEGRAM_BOT_TOKEN`, `GOOGLE_DRIVE_CREDENTIALS_JSON` (path to service account file), `DATABASE_URL` (Postgres connection string), `REMINDER_HOURS_BEFORE_DEADLINE` (default 6).

## Folder structure

```
assignments-management-ai-agent/
├── host/
│   ├── host.py              # AI host: loads LLM, connects to MCP servers, routes tool calls
│   ├── scheduler.py          # APScheduler job: runs every 30 min, checks deadlines, triggers reminder workflow
│   ├── mcp_client.py         # MCP client wrapper connecting to the 3 MCP servers
│   ├── llm.py                 # OpenRouter client wrapper (OpenAI-compatible)
│   ├── cli.py                 # Simple CLI entrypoint so I can type questions like "which students haven't submitted Assignment 2?" and get answers, for local testing without Telegram
│   └── Dockerfile
├── drive_mcp/
│   ├── server.py              # FastMCP server exposing: list_submission_files(folder_id), download_submission(file_id), get_submission_time(file_id)
│   ├── requirements.txt
│   └── Dockerfile
├── database_mcp/
│   ├── server.py              # FastMCP server exposing: get_students(), mark_submission(), list_missing_students(assignment_id), get_assignment(assignment_id), mark_reminder_sent(assignment_id)
│   ├── db.py                   # SQLAlchemy models + session handling for Postgres
│   ├── requirements.txt
│   └── Dockerfile
├── telegram_mcp/
│   ├── server.py               # FastMCP server exposing: send_message(student_id, message), broadcast(section, message)
│   ├── requirements.txt
│   └── Dockerfile
├── database/
│   └── schema.sql              # students, assignments, submissions tables per spec below
├── docker-compose.yml
├── .env.example
├── .gitignore
├── requirements.txt             # top-level, or per-service — your call, but keep it consistent
└── README.md
```

## Database schema

Use this schema (Postgres):

```sql
CREATE TABLE students (
    id SERIAL PRIMARY KEY,
    student_id VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    telegram_id VARCHAR(100),
    section VARCHAR(50)
);

CREATE TABLE assignments (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    drive_folder_id VARCHAR(255),
    deadline TIMESTAMP NOT NULL,
    reminder_sent BOOLEAN DEFAULT FALSE
);

CREATE TABLE submissions (
    id SERIAL PRIMARY KEY,
    assignment_id INT REFERENCES assignments(id),
    student_id INT REFERENCES students(id),
    submitted_at TIMESTAMP NOT NULL,
    UNIQUE(assignment_id, student_id)
);
```

Seed the database with a small set of fake demo data (5-8 students across 2 sections, 2-3 assignments with realistic deadlines, a few submissions) via a `seed.sql` or `seed.py` script, so the project is demoable immediately without needing real Google Drive data.

## MCP server details

### drive_mcp
- Wrap the Google Drive API (v3) using a service account (`GOOGLE_DRIVE_CREDENTIALS_JSON` env var pointing to a JSON key file).
- Tools:
  - `list_submission_files(folder_id: str) -> list[dict]` — returns file name, file id, modified time for files in a Drive folder.
  - `download_submission(file_id: str) -> bytes` — downloads a file (or returns a local path if downloaded to disk).
  - `get_submission_time(file_id: str) -> datetime` — returns the file's last modified time.
- If Drive credentials are not configured (env var missing), fall back to a **mock mode** that returns fake file listings from a local `mock_data/` folder, so the whole system still runs end-to-end without needing real Google Cloud setup. Log clearly when running in mock mode.

### database_mcp
- Connects to Postgres via `DATABASE_URL`.
- Tools:
  - `get_students(section: str | None = None) -> list[dict]`
  - `mark_submission(assignment_id: int, student_id: str, submitted_at: datetime) -> dict`
  - `list_missing_students(assignment_id: int) -> list[dict]`
  - `get_assignment(assignment_id: int) -> dict`
  - `mark_reminder_sent(assignment_id: int) -> dict`
  - Also add `get_submission_stats(assignment_id: int) -> dict` (counts submitted/missing) since the plan mentions "show submission statistics" as a professor query.

### telegram_mcp
- Uses `python-telegram-bot` (or raw Bot API via `httpx`) with `TELEGRAM_BOT_TOKEN`.
- Tools:
  - `send_message(student_telegram_id: str, message: str) -> dict`
  - `broadcast(section: str, message: str) -> dict` — needs to look up telegram_ids for a section (can call database_mcp indirectly, or host coordinates this — your call on cleanest design, document the choice in README).
- If `TELEGRAM_BOT_TOKEN` is missing, fall back to a **mock mode** that just logs messages to console instead of sending, so the system still runs without a real bot token.

## Host

- `host.py`: connects to all 3 MCP servers (via HTTP/SSE transport between Docker containers — do NOT use stdio since services are in separate containers), exposes their tools to the LLM as callable tools, and uses OpenRouter's chat completions with tool-calling to let the LLM decide which tools to call based on natural language input.
- `scheduler.py`: APScheduler job every 30 minutes:
  1. For each assignment, check if deadline is within `REMINDER_HOURS_BEFORE_DEADLINE` hours.
  2. If yes and `reminder_sent` is false: run the sync workflow (list drive files → mark submissions → list missing students → send reminders → mark_reminder_sent).
- `cli.py`: a simple REPL (`python cli.py`) where I can type natural language questions/commands and see the AI's response and which tools it called — this is my primary way to test and demo without needing a live Telegram bot.

## Docker Compose

- `postgres` service (postgres:16), with schema.sql and seed data auto-loaded via `docker-entrypoint-initdb.d`.
- `drive_mcp`, `database_mcp`, `telegram_mcp`, `host` — each built from their own Dockerfile, on the same Docker network, each MCP server exposing its port internally so `host` can reach them by service name (e.g. `http://database_mcp:8000`).
- `host` depends_on the three MCP services and postgres.
- All services read config from the root `.env` via `env_file`.
- One command should bring up the whole system: `docker compose up --build`.

## README.md

Write a clear README including:
- Project overview (1-2 paragraphs, can adapt the CV description style: AI-powered workflow automation for TAs using MCP).
- Architecture diagram (ASCII, similar structure to: Professor → Host (LLM + MCP Client + Scheduler) → Drive MCP / Database MCP / Telegram MCP → Google Drive / Postgres / Telegram).
- Setup instructions: copy `.env.example` to `.env`, fill in real values (or leave Drive/Telegram blank to run in mock mode), `docker compose up --build`.
- How to test: `docker compose exec host python cli.py` (or however you wire it) to open the REPL and ask questions like "Which students haven't submitted Assignment 2?".
- Explicitly note: Google Drive and Telegram both support a mock mode for demo purposes if credentials aren't provided.
- Mention this was built as part of a TA application project.

## Coding standards

- Type hints everywhere (Python 3.11+ style).
- Each MCP server should have basic error handling — don't let one bad Drive API call crash the whole server.
- Keep tool docstrings clear and descriptive since the LLM relies on them to decide when to call each tool — this matters a lot for tool-calling accuracy.
- Add a `.gitignore` covering: `.env`, `__pycache__/`, `*.pyc`, `.venv/`, `mock_data/downloads/` (if applicable).

## Final steps (do these last, after everything works)

1. Run `docker compose up --build` yourself and fix any errors until the stack starts cleanly (mock mode is fine for Drive/Telegram if I haven't provided real credentials).
2. Verify the CLI can answer at least: "which students haven't submitted Assignment 1?" and "show submission statistics for Assignment 1" using the seeded demo data.
3. `git init` (if not already a repo), `git remote add origin https://github.com/swalmi/assignments-management-ai-agent.git`, stage everything except `.env`, commit as `"Initial implementation: AI Assignment Submission Manager (MCP + OpenRouter)"`, and push to `main`.
4. Print a final summary of what was built, what's mocked vs real, and exactly which commands I need to run to try it myself.

Ask me clarifying questions only if something is truly blocking (e.g. git auth) — otherwise make reasonable decisions and keep going.
