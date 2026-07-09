"""
mcp_client.py — Talking to the MCP Servers
===========================================

This is the "phone operator" that connects the host to all
three MCP servers (database_mcp, drive_mcp, telegram_mcp).

Each MCP server lives in its own Docker container and exposes
tools over HTTP (SSE transport). This client:
  1. Discovers what tools each server offers
  2. Calls those tools when the AI asks for it
  3. Returns the results back
"""

import json
import logging
from typing import Any
from mcp import ClientSession
from mcp.client.sse import sse_client

logger = logging.getLogger(__name__)


class MCPServerConnection:
    """Represents one connection to one MCP server."""

    def __init__(self, name: str, url: str):
        self.name = name
        self.url = url
        self.session: ClientSession | None = None
        self.tools = []
        # Internal: keep references to context managers so we can close them later
        self._sse_ctx = None
        self._read_stream = None
        self._write_stream = None

    async def connect(self):
        """Connect to the MCP server and discover its tools."""
        logger.info(f"🔌 Connecting to {self.name} at {self.url}...")
        try:
            # sse_client() returns an async context manager.
            # We enter it manually so the streams stay alive for the whole session.
            self._sse_ctx = sse_client(self.url)
            self._read_stream, self._write_stream = await self._sse_ctx.__aenter__()

            # Same for ClientSession — enter it manually so it stays alive.
            self.session = await ClientSession(
                self._read_stream, self._write_stream
            ).__aenter__()

            # MCP needs an initialize handshake before any tool calls
            await self.session.initialize()

            # Ask the server: "what tools do you have?"
            response = await self.session.list_tools()
            self.tools = response.tools
            logger.info(
                f"  ✅ {self.name} connected. Tools: {[t.name for t in self.tools]}"
            )
        except Exception as e:
            logger.warning(f"  ⚠️  Could not connect to {self.name}: {e}")
            self.tools = []

    async def call_tool(self, tool_name: str, arguments: dict) -> Any:
        """Call a tool on this server and return the result as a dict."""
        if not self.session:
            return {"error": f"Not connected to {self.name}"}
        try:
            result = await self.session.call_tool(tool_name, arguments)
            # Convert the MCP result to something the LLM can understand
            content_list = []
            is_error = getattr(result, "isError", False)
            for block in getattr(result, "content", []):
                block_type = getattr(block, "type", "text")
                if block_type == "text":
                    content_list.append(getattr(block, "text", ""))
                else:
                    content_list.append(str(block))
            return {
                "status": "error" if is_error else "ok",
                "content": "\n".join(content_list),
            }
        except Exception as e:
            logger.error(f"❌ Tool call failed on {self.name}: {e}")
            return {"error": str(e)}

    async def disconnect(self):
        """Close the SSE streams and session gracefully."""
        if self.session:
            try:
                await self.session.__aexit__(None, None, None)
            except Exception:
                pass
        if self._sse_ctx:
            try:
                await self._sse_ctx.__aexit__(None, None, None)
            except Exception:
                pass


class MCPClientManager:
    """Manages connections to all three MCP servers."""

    def __init__(self):
        self.servers = {
            "database_mcp": MCPServerConnection(
                "database_mcp", "http://database_mcp:8001/sse"
            ),
            "drive_mcp": MCPServerConnection(
                "drive_mcp", "http://drive_mcp:8002/sse"
            ),
            "telegram_mcp": MCPServerConnection(
                "telegram_mcp", "http://telegram_mcp:8003/sse"
            ),
        }

    async def connect_all(self):
        for server in self.servers.values():
            await server.connect()

    def get_all_tools_openai_format(self) -> list[dict]:
        """Convert all MCP tools into OpenAI function-calling format."""
        openai_tools = []
        for server in self.servers.values():
            for tool in server.tools:
                openai_tools.append({
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description or "",
                        "parameters": tool.inputSchema or {},
                    },
                })
        return openai_tools

    def find_server_for_tool(self, tool_name: str) -> MCPServerConnection | None:
        for server in self.servers.values():
            for tool in server.tools:
                if tool.name == tool_name:
                    return server
        return None

    async def call_tool(self, tool_name: str, arguments: dict) -> Any:
        server = self.find_server_for_tool(tool_name)
        if not server:
            return {"error": f"Tool '{tool_name}' not found on any MCP server"}
        return await server.call_tool(tool_name, arguments)

    async def disconnect_all(self):
        for server in self.servers.values():
            await server.disconnect()