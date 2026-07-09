"""
database_mcp/server.py — The Database MCP Server
=================================================

This is an MCP server that talks to Postgres.
It turns database operations into "tools" that the
AI brain (host.py) can call whenever it needs info.

Think of it like: the AI asks "who's missing?",
and this server runs the SQL query and hands back
the answer. Neat, right?

Tools available:
  - get_students          → list all students
  - mark_submission       → record that a student turned in work
  - list_missing_students → find who hasn't submitted
  - get_assignment        → get details about one assignment
  - mark_reminder_sent    → mark that we sent a reminder
  - get_submission_stats  → get submitted/missing counts
"""

import sys
import os

# Add the parent directory so we can import db.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db import (
    get_students as db_get_students,
    mark_submission as db_mark_submission,
    list_missing_students as db_list_missing_students,
    get_assignment as db_get_assignment,
    mark_reminder_sent as db_mark_reminder_sent,
    get_submission_stats as db_get_submission_stats,
)
from fastmcp import FastMCP

# --- Create the MCP server ---
# This server will listen for requests from the host.
mcp = FastMCP("Database MCP Server")


@mcp.tool()
def get_students(section: str | None = None) -> list[dict]:
    """Get all students, optionally filter by section (e.g. "A" or "B").
    The LLM calls this when someone asks "who's in this class?"
    """
    return db_get_students(section)


@mcp.tool()
def mark_submission(assignment_id: int, student_id: str, submitted_at: str) -> dict:
    """Record that a student submitted an assignment.
    Pass in: assignment_id (number), student_id (string like "S1001"),
    submitted_at (ISO format time string like "2026-07-10T14:30:00").
    """
    from datetime import datetime
    try:
        dt = datetime.fromisoformat(submitted_at)
    except ValueError:
        return {"status": "error", "message": "Invalid date format. Use ISO format (e.g. 2026-07-10T14:30:00)"}
    return db_mark_submission(assignment_id, student_id, dt)


@mcp.tool()
def list_missing_students(assignment_id: int) -> list[dict]:
    """Find all students who haven't submitted a specific assignment yet.
    This is the TA's #1 question: "who still owes me work?"
    """
    return db_list_missing_students(assignment_id)


@mcp.tool()
def get_assignment(assignment_id: int) -> dict | None:
    """Get details about one assignment (title, deadline, etc.) by its ID."""
    return db_get_assignment(assignment_id)


@mcp.tool()
def mark_reminder_sent(assignment_id: int) -> dict:
    """Mark that we've already sent a Telegram reminder for this assignment.
    This stops the scheduler from sending duplicate reminders.
    """
    return db_mark_reminder_sent(assignment_id)


@mcp.tool()
def get_submission_stats(assignment_id: int) -> dict:
    """Get submission statistics for an assignment:
    how many turned it in, how many are missing, and the percentage.
    """
    return db_get_submission_stats(assignment_id)


# --- Start the server with SSE transport on port 8001 ---
if __name__ == "__main__":
    import asyncio
    asyncio.run(mcp.run_http_async(transport="sse", host="0.0.0.0", port=8001))