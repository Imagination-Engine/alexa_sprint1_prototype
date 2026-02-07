import asyncio
import io # Added missing import
import json
import sys # Import sys
from typing import List

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from schemas import IntentParseRequest, IntentParseResponse, Block
from intent_parser.main import parse_intent_to_blocks
from autogen.team import AgentTeam

# --- MCP Tool Imports ---
from mcp.server import router as mcp_router
from mcp import tools as mcp_tools # This import ensures register_all_tools() is called

# --- Memory Manager Import ---
from memory_manager import memory_manager

app = FastAPI(
    title="Imagination Canvas Backend",
    description="The core orchestration engine for the Imagination Canvas project.",
    version="1.0.0"
)

# Include the MCP router
app.include_router(mcp_router)


# Allow requests from the local React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class WebSocketWriter(io.TextIOBase):
    """A helper class to redirect stdout to a WebSocket."""
    def __init__(self, websocket: WebSocket, loop):
        self.websocket = websocket
        self.loop = loop
        self.buffer = []

    def write(self, s: str):
        self.buffer.append(s)
        if '\n' in s:
            # Send buffered lines
            full_message = "".join(self.buffer)
            self.buffer = []
            if full_message.strip(): # Avoid sending empty messages
                asyncio.run_coroutine_threadsafe(
                    self.websocket.send_text(full_message), self.loop
                )

    def flush(self):
        if self.buffer:
            full_message = "".join(self.buffer)
            self.buffer = []
            if full_message.strip():
                asyncio.run_coroutine_threadsafe(
                    self.websocket.send_text(full_message), self.loop
                )
            
@app.get("/")
async def read_root():
    return {"message": "Imagination Canvas Backend is running!"}

@app.post("/parse-intent", response_model=IntentParseResponse)
async def parse_intent(request: IntentParseRequest):
    """
    Receives a user's natural language intent and returns a list of
    decomposed canvas blocks.
    """
    blocks = parse_intent_to_blocks(request.intent)
    # Add generated blocks to vector memory
    for block in blocks:
        await memory_manager.add_block_to_memory(
            block_id=block.id,
            content=block.content.get("source", "") or block.content.get("document", "") or "",
            metadata={
                "type": block.type,
                "title": block.metadata.title,
                "created_at": block.metadata.created_at.isoformat() if block.metadata.created_at else None,
            }
        )
    return {"blocks": blocks}

@app.websocket("/ws/start-conversation")
async def start_conversation(websocket: WebSocket):
    await websocket.accept()
    original_stdout = sys.stdout # Save original stdout
    try:
        message = await websocket.receive_text()
        blocks_data = json.loads(message)
        blocks = [Block(**b) for b in blocks_data]

        agent_team = AgentTeam(blocks)
        
        loop = asyncio.get_running_loop()
        websocket_writer = WebSocketWriter(websocket, loop)
        
        sys.stdout = websocket_writer # Redirect stdout

        await websocket.send_text("Agent team is starting the conversation...\n")
        
        await agent_team.start_chat()

        await websocket.send_text("\nConversation finished.")

    except WebSocketDisconnect:
        print("Client disconnected", file=original_stdout) # Print to original stdout
    except Exception as e:
        print(f"An error occurred: {e}", file=original_stdout) # Print to original stdout
        await websocket.send_text(f"An error occurred: {e}")
    finally:
        sys.stdout = original_stdout # Restore original stdout
        await websocket.close()
