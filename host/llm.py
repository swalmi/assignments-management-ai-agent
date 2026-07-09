"""
llm.py — Talking to the AI Brain (OpenRouter)
===============================================

This file wraps OpenRouter's API so we can send questions
to the LLM and get answers back. OpenRouter is like a
middleman — it gives us access to GPT-4o (and other models)
without needing a direct OpenAI subscription.

How it works:
  1. We send a message + a list of available tools to OpenRouter
  2. OpenRouter's AI decides: either answer the question directly,
     OR call one of the tools (like "list_missing_students")
  3. We get back either text or a tool-call request

The model (e.g. gpt-4o) is configurable in .env via OPENROUTER_MODEL.
"""

import os
import json
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)


class LLMClient:
    """A friendly wrapper around OpenRouter's chat API.

    You give it a system prompt and a list of tools,
    then call ask() with the user's question.
    """

    def __init__(self):
        self.api_key = os.environ.get("OPENROUTER_API_KEY", "")
        self.model = os.environ.get("OPENROUTER_MODEL", "openai/gpt-4o")

        if not self.api_key:
            logger.warning("⚠️  OPENROUTER_API_KEY is not set! The AI won't work.")

        if self.api_key:
            self.client = OpenAI(
                api_key=self.api_key,
                base_url="https://openrouter.ai/api/v1",
            )
        else:
            self.client = None

    def ask(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        """Send a question to the AI and get the response.

        Args:
            messages: conversation history
            tools: list of MCP tools in OpenAI format (what the AI can call)

        Returns:
            Either a text answer or a request to call a tool
        """
        kwargs = {
            "model": self.model,
            "messages": messages,
        }
        if tools:
            kwargs["tools"] = tools

        if not self.client:
            return {"content": "⚠️  OpenRouter API key not configured. Set OPENROUTER_API_KEY in .env"}

        try:
            response = self.client.chat.completions.create(**kwargs)
            choice = response.choices[0]

            result = {"content": choice.message.content or ""}

            if choice.message.tool_calls:
                result["tool_calls"] = [
                    {
                        "id": tc.id,
                        "name": tc.function.name,
                        "arguments": json.loads(tc.function.arguments),
                    }
                    for tc in choice.message.tool_calls
                ]

            return result

        except Exception as e:
            logger.error(f"❌ LLM call failed: {e}")
            return {"content": f"Sorry, I couldn't reach the AI: {str(e)}"}

    def add_tool_result(self, messages: list[dict], tool_call_id: str, result: str) -> list[dict]:
        """Add the result of a tool call back to the conversation.

        After the AI calls a tool (like list_missing_students),
        we run the tool, and feed the result back to the AI
        so it can formulate its answer to the user.
        """
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call_id,
            "content": str(result),
        })
        return messages