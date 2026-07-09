# ============================================================
# database_mcp Dockerfile
# ============================================================
# A lightweight Python container that runs the Database MCP server.
# It connects to Postgres and exposes MCP tools over SSE on port 8001.

FROM python:3.11-slim

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the server code
COPY server.py .
COPY db.py .

# The server listens on port 8001 for MCP connections
EXPOSE 8001

# Run the database MCP server
CMD ["python", "server.py"]