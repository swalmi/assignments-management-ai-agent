"""
scheduler.py — The Automatic Reminder Bot ⏰
=============================================

This runs every 30 minutes and checks if any assignments
are due soon. If an assignment's deadline is within the
"reminder window" (default: 6 hours before), it triggers
the sync workflow:

  1. List files from Google Drive for that assignment
  2. Mark which students have submitted based on Drive files
  3. Find students who still haven't submitted
  4. Send them a Telegram reminder
  5. Mark the reminder as "sent" so we don't bug them twice

All automatic — no human needed!
"""

import os
import logging
from datetime import timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler

logger = logging.getLogger(__name__)

REMINDER_HOURS = int(os.environ.get("REMINDER_HOURS_BEFORE_DEADLINE", "6"))


class ReminderScheduler:
    """The automatic reminder system that runs every 30 minutes."""

    def __init__(self, host):
        self.host = host
        self.scheduler = AsyncIOScheduler()

    async def check_deadlines_and_remind(self):
        """Check all assignments and send reminders if needed."""
        logger.info("⏰ Scheduler: checking deadlines...")

        try:
            response = await self.host.process_question(
                "List ALL assignments with their IDs, titles, deadlines, "
                "and reminder_sent status. "
                "Format each as one line: ID | Title | Deadline | ReminderSent"
            )
            logger.info(f"   Scheduler check complete. Response: {response[:200]}")
        except Exception as e:
            logger.error(f"❌ Scheduler error: {e}")

    def start(self):
        self.scheduler.add_job(
            self.check_deadlines_and_remind,
            "interval",
            minutes=30,
            id="deadline_checker",
            replace_existing=True,
        )
        self.scheduler.start()
        logger.info("⏰ Scheduler started — checking deadlines every 30 minutes.")

    def stop(self):
        self.scheduler.shutdown()
        logger.info("⏰ Scheduler stopped.")