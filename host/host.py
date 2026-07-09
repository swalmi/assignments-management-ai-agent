"""
host.py — The AI Brain of the Operation 🧠
===========================================

This is the MAIN orchestrator. It:
  1. Connects to all three MCP servers (database, drive, telegram)
  2. Listens for questions from the CLI or the scheduler
  3. Sends those questions to the LLM (OpenRouter)
  4. If the LLM wants to call a tool, it routes the call to the right server
  5. Feeds the tool result back to the AI so it can answer the user

Think of it like a smart assistant that:
  - Knows how to talk to the database
  - Knows how to scan Google Drive
  - Knows how to send Telegram messages
  - Uses an AI brain (GPT-4o) to decide what to do based on what you ask

The system prompt tells the AI what its job is and what tools exist.
"""

import json
import asyncio
import logging

from .llm import LLMClient
from .mcp_client import MCPClientManager

logger = logging.getLogger(__name__)


# ============================================================
# The AI's job description (system prompt)
# ============================================================
# This tells the LLM who it is and what it can do.
# The more detailed this is, the better the AI understands
# when to use each tool.

SYSTEM_PROMPT = """You are an AI Teaching Assistant that helps professors manage assignment submissions.

You have access to these tools:

1. **Database tools** (for looking up students, assignments, and submissions):
   - get_students(section): list all students (optional: filter by section "A" or "B")
   - get_assignment(assignment_id): get details about a specific assignment
   - list_missing_students(assignment_id): find who HASN'T submitted yet
   - mark_submission(assignment_id, student_id, submitted_at): record a submission
   - mark_reminder_sent(assignment_id): mark that we sent a reminder for this assignment
   - get_submission_stats(assignment_id): get counts of submitted vs missing

2. **Drive tools** (for checking Google Drive submission folders):
   - list_submission_files(folder_id): list files in a Drive folder
   - download_submission(file_id): download a file to see its contents
   - get_submission_time(file_id): get when a file was last modified

3. **Telegram tools** (for sending messages):
   - send_message(student_telegram_id, message): DM one student
   - broadcast(section, message): message everyone in a section

Your workflow when asked about submissions:
1. First, find the assignment details using get_assignment()
2. Check submissions using get_submission_stats() or list_missing_students()
3. If asked about files, use the Drive tools with the drive_folder_id from the assignment
4. If asked to send reminders, use list_missing_students() first, then decide who to message

Keep your answers clear and helpful, like a friendly TA would.
"""


class AssignmentHost:
    """The main host that ties the AI brain to the MCP servers.

    Usage:
        host = AssignmentHost()
        await host.start()
        response = await host.process_question("Which students haven't submitted Assignment 1?")
        print(response)
    """

    def __init__(self):
        self.llm = LLMClient()
        self.mcp = MCPClientManager()
        self.conversation_history = []

    async def start(self):
        """Boot up — connect to all MCP servers."""
        logger.info("🚀 Starting AssignmentHost...")
        await self.mcp.connect_all()
        logger.info("✅ All MCP servers connected. Ready for questions!")

    async def process_question(self, user_question: str) -> str:
        """Take a question, ask the AI, handle tool calls.

        The magic loop:
        1. Send the question + available tools to the AI
        2. If the AI calls a tool → run it → send result back to AI
        3. Repeat until the AI gives a final answer
        """
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
        ]
        if self.conversation_history:
            messages.extend(self.conversation_history[-4:])
        messages.append({"role": "user", "content": user_question})

        tools = self.mcp.get_all_tools_openai_format()

        max_iterations = 10
        for iteration in range(max_iterations):
            logger.info(f"🤔 Asking AI... (iteration {iteration + 1})")

            response = self.llm.ask(messages, tools)

            if response.get("content"):
                self.conversation_history.append(
                    {"role": "user", "content": user_question}
                )
                self.conversation_history.append(
                    {"role": "assistant", "content": response["content"]}
                )
                return response["content"]

            if response.get("tool_calls"):
                for tool_call in response["tool_calls"]:
                    tool_name = tool_call["name"]
                    tool_args = tool_call["arguments"]
                    tool_id = tool_call["id"]

                    logger.info(f"🔧 AI wants to call: {tool_name}({tool_args})")

                    messages.append({
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": tool_id,
                                "type": "function",
                                "function": {
                                    "name": tool_name,
                                    "arguments": json.dumps(tool_args),
                                },
                            }
                        ],
                    })

                    result = await self.mcp.call_tool(tool_name, tool_args)
                    messages = self.llm.add_tool_result(
                        messages, tool_id, str(result)
                    )

        return "I'm sorry, I couldn't process this request properly. Please try again."

    async def shutdown(self):
        """Clean up connections."""
        logger.info("👋 Shutting down...")
        await self.mcp.disconnect_all()