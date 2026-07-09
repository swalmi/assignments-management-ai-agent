"""
drive_mcp/server.py — The Google Drive MCP Server
==================================================

This server lets the AI check what files are in a Google Drive folder.
It can:
  - list files in a folder (name, id, last modified time)
  - download a file by its ID
  - get the last-modified time of a file

🚨 MOCK MODE ALERT 🚨
If you don't have Google Drive credentials (GOOGLE_DRIVE_CREDENTIALS_JSON
is not set), this server runs in MOCK MODE. Instead of calling Google,
it returns pretend file listings so you can still test the system end-to-end.
"""

import os
import json
import logging
from datetime import datetime
from fastmcp import FastMCP

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("drive_mcp")

mcp = FastMCP("Drive MCP Server")

# --- Check if we have real Google Drive credentials ---
# If the env var is empty, we go into mock mode.
# Mock mode = pretend data so you can test without setting up Google Cloud.
GOOGLE_DRIVE_CREDENTIALS = os.environ.get("GOOGLE_DRIVE_CREDENTIALS_JSON", "")
USE_MOCK = not GOOGLE_DRIVE_CREDENTIALS

if USE_MOCK:
    logger.info("🎭 DRIVE MOCK MODE — No Google credentials found. Using fake data.")
else:
    logger.info("✅ Real Google Drive mode — credentials file found.")
    # We'll set up the Google Drive API client later if we need it
    # (but since most demos use mock mode, let's keep it simple)


# ============================================================
# MOCK DATA — pretend files in a pretend Google Drive folder
# ============================================================
# When mock mode is on, this is what gets returned instead of
# actually talking to Google Drive.

MOCK_FILES = {
    "folder_demo_01": [  # Assignment 1 folder
        {"name": "S1001_assignment1.py", "id": "mock_file_101", "modifiedTime": "2026-07-09T14:30:00Z"},
        {"name": "S1002_assignment1.py", "id": "mock_file_102", "modifiedTime": "2026-07-09T11:00:00Z"},
        {"name": "S1004_assignment1.py", "id": "mock_file_104", "modifiedTime": "2026-07-09T15:00:00Z"},
        {"name": "S1005_assignment1.py", "id": "mock_file_105", "modifiedTime": "2026-07-09T13:00:00Z"},
        {"name": "S1007_assignment1.py", "id": "mock_file_107", "modifiedTime": "2026-07-09T12:00:00Z"},
    ],
    "folder_demo_02": [  # Assignment 2 folder
        {"name": "S1001_assignment2.py", "id": "mock_file_201", "modifiedTime": "2026-07-08T10:00:00Z"},
        {"name": "S1003_assignment2.py", "id": "mock_file_203", "modifiedTime": "2026-07-08T21:00:00Z"},
        {"name": "S1006_assignment2.py", "id": "mock_file_206", "modifiedTime": "2026-07-09T10:00:00Z"},
    ],
    "folder_demo_03": [  # Assignment 3 folder — nobody submitted yet!
    ],
}

MOCK_FILE_CONTENTS = {
    "mock_file_101": "print('Hello from Alice!')",
    "mock_file_102": "print('Bob was here')",
    "mock_file_104": "# Diana's solution",
    "mock_file_105": "# Eve's solution",
    "mock_file_107": "# Grace's solution",
}


# ============================================================
# TOOL 1: list_submission_files
# ============================================================
@mcp.tool()
def list_submission_files(folder_id: str) -> list[dict]:
    """List all files in a Google Drive folder.
    Give it a folder_id (string), and it returns a list of files
    with their name, file_id, and last modified time.

    The LLM calls this to find out what students have submitted
    by looking at the files sitting in the Drive folder.
    """
    if USE_MOCK:
        logger.info(f"📂 MOCK: Listing files in folder '{folder_id}'")
        files = MOCK_FILES.get(folder_id, [])
        logger.info(f"   Found {len(files)} mock files")
        return files

    # --- REAL GOOGLE DRIVE CODE (only runs if credentials are set) ---
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build

        # Read the service account credentials
        with open(GOOGLE_DRIVE_CREDENTIALS, "r") as f:
            creds_json = json.load(f)
        creds = service_account.Credentials.from_service_account_info(
            creds_json,
            scopes=["https://www.googleapis.com/auth/drive.readonly"],
        )
        service = build("drive", "v3", credentials=creds)

        # Ask Google Drive: "what files are in this folder?"
        results = service.files().list(
            q=f"'{folder_id}' in parents and trashed=false",
            fields="files(id, name, modifiedTime)",
        ).execute()

        files = results.get("files", [])
        return [
            {
                "name": f["name"],
                "id": f["id"],
                "modifiedTime": f["modifiedTime"],
            }
            for f in files
        ]
    except Exception as e:
        logger.error(f"❌ Google Drive API error: {e}")
        return [{"error": str(e)}]


# ============================================================
# TOOL 2: download_submission
# ============================================================
@mcp.tool()
def download_submission(file_id: str) -> dict:
    """Download a file from Google Drive by its file_id.
    Returns the file contents as a string (or a message if it failed).
    """
    if USE_MOCK:
        logger.info(f"📄 MOCK: Downloading file '{file_id}'")
        content = MOCK_FILE_CONTENTS.get(file_id, "// File not found in mock data")
        return {"file_id": file_id, "content": content}

    # --- REAL GOOGLE DRIVE CODE ---
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build

        with open(GOOGLE_DRIVE_CREDENTIALS, "r") as f:
            creds_json = f.load(f.read())
        creds = service_account.Credentials.from_service_account_info(
            creds_json,
            scopes=["https://www.googleapis.com/auth/drive.readonly"],
        )
        service = build("drive", "v3", credentials=creds)

        # Download the file content
        request = service.files().get_media(fileId=file_id)
        content = request.execute()
        return {"file_id": file_id, "content": content.decode("utf-8", errors="replace")}
    except Exception as e:
        logger.error(f"❌ Download error: {e}")
        return {"file_id": file_id, "error": str(e)}


# ============================================================
# TOOL 3: get_submission_time
# ============================================================
@mcp.tool()
def get_submission_time(file_id: str) -> str:
    """Get the last-modified time of a file in Drive.
    Returns an ISO format timestamp like "2026-07-09T14:30:00Z".

    This is how we figure out WHEN a student submitted their work.
    """
    if USE_MOCK:
        logger.info(f"⏰ MOCK: Getting submission time for file '{file_id}'")
        # Look through all mock files to find this one
        for folder_files in MOCK_FILES.values():
            for f in folder_files:
                if f["id"] == file_id:
                    return f["modifiedTime"]
        return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

    # --- REAL GOOGLE DRIVE CODE ---
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build

        with open(GOOGLE_DRIVE_CREDENTIALS, "r") as f:
            creds_json = json.load(f)
        creds = service_account.Credentials.from_service_account_info(
            creds_json,
            scopes=["https://www.googleapis.com/auth/drive.readonly"],
        )
        service = build("drive", "v3", credentials=creds)

        file_meta = service.files().get(fileId=file_id, fields="modifiedTime").execute()
        return file_meta["modifiedTime"]
    except Exception as e:
        logger.error(f"❌ Get time error: {e}")
        return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")


# --- Start the server with SSE transport on port 8002 ---
if __name__ == "__main__":
    import asyncio
    asyncio.run(mcp.run_http_async(transport="sse", host="0.0.0.0", port=8002))