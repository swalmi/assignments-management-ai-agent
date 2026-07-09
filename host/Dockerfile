# ============================================================
# host Dockerfile — The AI Brain Container 🧠
# ============================================================
# This container runs the AI host that connects to all three
# MCP servers and talks to OpenRouter's LLM.
#
# Two ways to use it:
#   python -m host.cli   → interactive chat (type questions!)
#   python -m host.host   → runs the AI + scheduler (in future)

FROM python:3.11-slim

WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire host package
COPY . /app/host/

# Make the host/ folder importable as a Python package
ENV PYTHONPATH=/app

# Default: print a help message
CMD ["python", "-m", "host.cli"]