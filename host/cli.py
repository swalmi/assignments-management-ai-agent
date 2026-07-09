"""
cli.py — The Command-Line Interface 💬
=======================================

This is YOUR window into the system. Run this file and you
get a REPL (Read-Eval-Print Loop) where you can type questions
in plain English and the AI will answer them.

Example questions you can try:
  - "Which students haven't submitted Assignment 1?"
  - "Show submission statistics for Assignment 1"
  - "Who is in section A?"
  - "List all assignments"

The AI figures out which tools to call and gives you an answer.
No coding needed — just type and ask!

Usage:
    python -m host.cli               (from project root)
    docker compose exec host python -m host.cli   (in Docker)
"""

import asyncio
import logging
import sys
import os

# Make Python find the host/ package
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from host.host import AssignmentHost

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)


async def main():
    host = AssignmentHost()
    try:
        await host.start()
    except Exception as e:
        print(f"\n⚠️  Could not connect to MCP servers: {e}")
        print("   Make sure 'docker compose up' is running first.\n")
        return

    print("\n" + "=" * 60)
    print("  🤖 AI Assignment Submission Manager")
    print("  Type your questions in plain English.")
    print("  Type 'quit' or 'exit' to stop.")
    print("=" * 60 + "\n")

    while True:
        try:
            question = input("🧑‍🏫 You > ").strip()
            if question.lower() in ("quit", "exit", "q"):
                print("👋 Goodbye!")
                break
            if not question:
                continue
            print(f"🤖 AI   > ", end="", flush=True)
            response = await host.process_question(question)
            print(response)
            print()
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}\n")

    await host.shutdown()


if __name__ == "__main__":
    asyncio.run(main())