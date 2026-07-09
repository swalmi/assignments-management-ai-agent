# AI Assignment Submission Manager

**An AI-powered backend for university TAs** — tracks assignment submissions, detects missing students, sends Telegram reminders, and lets professors ask questions in plain English.

Built with **MCP (Model Context Protocol)**, **OpenRouter (GPT-4o)**, **Postgres**, and **Docker**.

---

## Architecture

```
┌──────────────┐     ┌──────────────────────────────────────┐
│   Professor   │     │           HOST (Docker)              │
│  (CLI / REPL) │────▶│  ┌─────────┐  ┌──────────────┐     │
└──────────────┘     │  │  LLM    │  │  Scheduler   │     │
                     │  │(GPT-4o) │  │(every 30min) │     │
                     │  └────┬────┘  └──────┬───────┘     │
                     │       │              │              │
                     │  ┌────▼──────────────▼───────┐      │
                     │  │     MCP Client Manager    │      │
                     │  └────┬──────────┬──────────┬┘      │
                     └───────┼──────────┼──────────┼───────┘
                             │          │          │
              ┌──────────────┼──────────┼──────────┼──────────┐
              │              │          │          │          │
         ┌────▼────┐  ┌─────▼─────┐  ┌─▼────────┐  │         │
         │Postgres │  │Database   │  │ Drive    │  │         │
         │  DB     │◀─│ MCP       │  │ MCP      │  │         │
         │ :5432   │  │ :8001     │  │ :8002    │  │         │
         └─────────┘  └───────────┘  └──────────┘  │         │
                                                    │         │
                              ┌─────────────────────▼──────┐  │
                              │  Telegram MCP              │  │
                              │  :8003                     │  │
                              │  (mock mode if no token)   │  │
                              └────────────────────────────┘  │
              └───────────────────────────────────────────────┘
```

## What's Inside

| Service | What it does |
|---------|-------------|
| **host/** | AI brain. Connects to all MCP servers, talks to OpenRouter, routes tool calls |
| **database_mcp/** | MCP server that queries Postgres (students, assignments, submissions) |
| **drive_mcp/** | MCP server that scans Google Drive folders (mock mode available) |
| **telegram_mcp/** | MCP server that sends Telegram messages (mock mode available) |
| **database/** | SQL schema + seed data (auto-loaded on first startup) |

## Quick Start

### 1. Clone and configure

```bash
cp .env.example .env
# Edit .env — fill in OPENROUTER_API_KEY at minimum
# Leave TELEGRAM_BOT_TOKEN and GOOGLE_DRIVE_CREDENTIALS_JSON blank
# to run in mock mode (everything still works end-to-end!)
```

### 2. Start everything

```bash
docker compose up --build
```

This starts Postgres, all three MCP servers, and the host.

### 3. Ask questions (in a second terminal)

```bash
docker compose exec host python -m host.cli
```

Type questions like:
- *"Which students haven't submitted Assignment 1?"*
- *"Show submission statistics for Assignment 1"*
- *"Who is in section A?"*
- *"List all assignments"*
- *"Which students are missing Assignment 2?"*

The AI figures out which tools to call and gives you an answer.

## Mock Mode

Both **Google Drive** and **Telegram** have mock modes:

- **Drive mock**: if `GOOGLE_DRIVE_CREDENTIALS_JSON` is empty, the Drive MCP returns pretend file listings from hardcoded demo data.
- **Telegram mock**: if `TELEGRAM_BOT_TOKEN` is empty, messages are logged to console instead of sent.

This means the entire system runs end-to-end without any real API credentials!

## Demo Data

The database comes pre-loaded with:
- **8 students** across 2 sections (A and B)
- **3 assignments** with realistic deadlines
- **Some submissions** already recorded (some students missing)

This lets you test queries immediately.

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENROUTER_API_KEY` | **Yes** | Your OpenRouter API key |
| `OPENROUTER_MODEL` | No | Model name (default: `openai/gpt-4o`) |
| `TELEGRAM_BOT_TOKEN` | No | Telegram bot token (blank = mock mode) |
| `GOOGLE_DRIVE_CREDENTIALS_JSON` | No | Path to Google service account JSON (blank = mock mode) |
| `DATABASE_URL` | No | Postgres connection string (has a sensible default for Docker) |
| `REMINDER_HOURS_BEFORE_DEADLINE` | No | When to send reminders (default: 6 hours before deadline) |

## Built With

- [FastMCP](https://github.com/jlowin/fastmcp) — Python MCP framework
- [OpenRouter](https://openrouter.ai) — Multi-model LLM API
- [PostgreSQL](https://www.postgresql.org/) — Relational database
- [Docker Compose](https://docs.docker.com/compose/) — Container orchestration
- [APScheduler](https://apscheduler.readthedocs.io/) — Scheduled job runner

---

*Built as part of a TA application project.*