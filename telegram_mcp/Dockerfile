# ============================================================
# telegram_mcp Dockerfile
# ============================================================
# Runs the Telegram MCP server on port 8003.
# In mock mode (no bot token), messages are logged to console.
# In real mode, it sends messages via the Telegram Bot API.

FROM python:3.11-slim

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the server code
COPY server.py .

# The server listens on port 8003 for MCP connections
EXPOSE 8003

# Run the Telegram MCP server
CMD ["python", "server.py"]