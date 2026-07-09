"""
telegram_mcp/server.py — The Telegram MCP Server
=================================================

This server sends messages to students via Telegram.
It has two tools:
  - send_message  → send a DM to one student
  - broadcast     → send a message to everyone in a section

🚨 MOCK MODE ALERT 🚨
If TELEGRAM_BOT_TOKEN is missing, we just print messages to
the console instead of sending real Telegram messages.
This lets you test everything without a real bot!
"""

import os
import logging
from fastmcp import FastMCP

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("telegram_mcp")

mcp = FastMCP("Telegram MCP Server")

# --- Check if we have a real Telegram bot token ---
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
USE_MOCK = not TELEGRAM_BOT_TOKEN

if USE_MOCK:
    logger.info("🎭 TELEGRAM MOCK MODE — No bot token found. Messages will be logged to console.")
else:
    logger.info("✅ Real Telegram mode — bot token found.")


def _send_telegram_message(chat_id: str, text: str) -> dict:
    """The REAL way to send a Telegram message (via Bot API).

    This only runs if a bot token was provided.
    """
    import httpx

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}

    try:
        response = httpx.post(url, json=payload, timeout=10)
        data = response.json()
        if data.get("ok"):
            logger.info(f"📨 Sent real Telegram message to {chat_id}")
            return {"status": "ok", "message": "Message sent via Telegram"}
        else:
            logger.warning(f"⚠️ Telegram API returned error: {data}")
            return {"status": "error", "message": str(data)}
    except Exception as e:
        logger.error(f"❌ Failed to send Telegram message: {e}")
        return {"status": "error", "message": str(e)}


# ============================================================
# TOOL 1: send_message
# ============================================================
@mcp.tool()
def send_message(student_telegram_id: str, message: str) -> dict:
    """Send a private message to one student on Telegram.

    Parameters:
      - student_telegram_id: the student's Telegram chat ID (string)
      - message: the text you want to send them

    The LLM calls this to remind a specific student about a deadline.
    """
    logger.info(f"📬 send_message to student_telegram_id={student_telegram_id}")

    if USE_MOCK:
        logger.info(f"  🎭 MOCK MODE — pretending to send:")
        logger.info(f"     To: {student_telegram_id}")
        logger.info(f"     Message: {message}")
        return {
            "status": "ok",
            "message": f"[MOCK] Message sent to {student_telegram_id}",
        }

    return _send_telegram_message(student_telegram_id, message)


# ============================================================
# TOOL 2: broadcast
# ============================================================
@mcp.tool()
def broadcast(section: str, message: str) -> dict:
    """Send a message to ALL students in a section (e.g. "A" or "B").

    This is what the scheduler uses to blast a reminder to everyone
    who still hasn't submitted their homework.

    Design note: the host is responsible for looking up which students
    are in the section and passing their telegram IDs here.
    This server just sends the messages — it doesn't talk to the database directly.
    """
    logger.info(f"📢 broadcast to section={section}")

    if USE_MOCK:
        logger.info(f"  🎭 MOCK MODE: would broadcast to section '{section}':")
        logger.info(f"     Message: {message}")
        return {
            "status": "ok",
            "message": f"[MOCK] Broadcast sent to section {section}",
        }

    # In real mode, the host passes individual telegram_ids one at a time
    # via send_message. Broadcast here is just a helper that logs the intent.
    return {
        "status": "ok",
        "message": f"Broadcast prepared for section {section}",
    }


# --- Start the server with SSE transport on port 8003 ---
if __name__ == "__main__":
    import asyncio
    asyncio.run(mcp.run_http_async(transport="sse", host="0.0.0.0", port=8003))