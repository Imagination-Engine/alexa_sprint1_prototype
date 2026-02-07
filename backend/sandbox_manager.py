# imagination_canvas/backend/sandbox_manager.py

import os
import httpx
from dotenv import load_dotenv

load_dotenv()

CLOUDFLARE_ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")
CLOUDFLARE_API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN")
# This will be the URL of your deployed worker
WORKER_URL = os.getenv("CLOUDFLARE_WORKER_URL", "https://imagination-canvas-sandbox.your-username.workers.dev")

# Use an async client for FastAPI
client = httpx.AsyncClient()

async def execute_code_in_sandbox(code: str, language: str = "python") -> dict:
    """
    Sends code to the Cloudflare Worker to be executed in a Durable Object sandbox.
    """
    if not WORKER_URL or "your-username" in WORKER_URL:
        print(f"Sandbox is in mock mode. CLOUDFLARE_WORKER_URL is not set or is a placeholder.")
        # Return a mock response for local development without a deployed worker
        return {
            "stdout": f"[MOCK] Executed code: \n{code}",
            "stderr": "",
            "files": { "output.json": { "status": "mock_complete" } },
            "exit_code": 0,
            "runtime_ms": 50,
            "memory_mb": 25
        }

    headers = {
        "Content-Type": "application/json",
        # You might want to add auth between your backend and worker
        # "Authorization": f"Bearer {CLOUDFLARE_API_TOKEN}"
    }

    payload = {
        "code": code,
        "language": language,
    }

    try:
        response = await client.post(WORKER_URL, json=payload, headers=headers, timeout=60.0)
        response.raise_for_status()  # Raise an exception for bad status codes
        return response.json()
    except httpx.HTTPStatusError as e:
        print(f"HTTP error calling sandbox worker: {e.response.text}")
        return {"error": "Failed to execute code in sandbox", "details": e.response.text}
    except Exception as e:
        print(f"Error calling sandbox worker: {e}")
        return {"error": "An unexpected error occurred", "details": str(e)}
