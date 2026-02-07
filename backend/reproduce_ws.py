import asyncio
import websockets
import json

async def test_websocket():
    uri = "ws://localhost:8000/ws/start-conversation"
    async with websockets.connect(uri) as websocket:
        # Create a dummy block
        blocks_data = [
            {
                "id": "test_block_1",
                "type": "CONTENT",
                "metadata": {"title": "Test Block"},
                "content": {"text": "This is a test block to trigger the agent team."}
            }
        ]
        
        await websocket.send(json.dumps(blocks_data))
        
        try:
            while True:
                message = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                print(f"Received: {message}")
                if "TERMINATE" in message or "Conversation finished" in message:
                    break
        except asyncio.TimeoutError:
            print("Timeout waiting for response (this might be okay if agents are slow, but connection didn't crash immediately)")
        except websockets.exceptions.ConnectionClosed as e:
            print(f"Connection closed: {e}")

if __name__ == "__main__":
    asyncio.run(test_websocket())
