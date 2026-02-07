# imagination_canvas/backend/autogen/team.py
import asyncio
import httpx
import json
from typing import List, Dict, Any, Awaitable, Callable

# Corrected imports based on modern AutoGen documentation
from autogen_agentchat.agents import AssistantAgent
from autogen_ext.models.ollama import OllamaChatCompletionClient
from autogen_agentchat.teams import RoundRobinGroupChat
from schemas import Block

# --- MCP Tool Wrapper ---
# This remains the same, as it's our custom client to the MCP server.
async def mcp_tool_wrapper(tool_name: str, **kwargs: Any) -> str:
    """
    A generic wrapper to execute any tool via the MCP server.
    Returns a string representation of the JSON result for the agent.
    """
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                "http://localhost:8000/mcp/execute",
                json={"tool_name": tool_name, "arguments": kwargs},
                timeout=120.0
            )
            response.raise_for_status()
            # Agents work best with string outputs from tools
            return json.dumps(response.json())
        except httpx.HTTPStatusError as e:
            error_details = {"error": f"HTTP Error: {e.response.status_code}", "details": e.response.text}
            return json.dumps(error_details)
        except Exception as e:
            error_details = {"error": "An unexpected error occurred", "details": str(e)}
            return json.dumps(error_details)

class AgentTeam:
    def __init__(self, blocks: List[Block]):
        self.blocks = blocks
        self.tool_schemas: List[Dict[str, Any]] = []

    async def _fetch_tool_schemas(self):
        """Fetches the available tool schemas from the MCP server."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get("http://localhost:8000/mcp/tools")
                response.raise_for_status()
                self.tool_schemas = response.json().get("tools", [])
        except Exception as e:
            print(f"Could not fetch tools from MCP server: {e}")
            self.tool_schemas = []

    def _get_tool_user_system_prompt(self) -> str:
        """Generates the system prompt for the tool-using agent."""
        # The modern `tools` parameter requires schemas to be in the OpenAI format.
        # We can just provide our single wrapper.
        return (
            "You are a helpful AI assistant. Solve tasks using your tools. "
            "You have one tool available: `mcp_tool_wrapper` which can call other tools. "
            "Use it to execute tasks like searching the web, running code, or writing files. "
            "Analyze the user's request, plan the steps, and use the wrapper to execute them. "
            "Reply with 'TERMINATE' when the task has been fully completed."
        )

    async def start_chat(self):
        """Initializes agents with MCP tools and starts the conversation."""
        await self._fetch_tool_schemas()

        # 1. Correctly configure the client for Ollama
        ollama_client = OllamaChatCompletionClient(
            model="mistral",
            host="http://localhost:11434"
        )

        # 2. Instantiate agents with the correct parameters
        tool_user_agent = AssistantAgent(
            name="ToolUserAgent",
            model_client=ollama_client,
            system_message=self._get_tool_user_system_prompt(),
            # Register the single MCP wrapper function
            tools=[mcp_tool_wrapper]
        )

        # 3. Use RoundRobinGroupChat instead of GroupChat/Manager
        from autogen_agentchat.conditions import TextMentionTermination
        
        group_chat = RoundRobinGroupChat(
            participants=[tool_user_agent],
            termination_condition=TextMentionTermination("TERMINATE")
        )

        # Helper for JSON serialization
        def json_serial(obj):
            """JSON serializer for objects not serializable by default json code"""
            from datetime import datetime
            if isinstance(obj, datetime):
                return obj.isoformat()
            raise TypeError (f"Type {type(obj)} not serializable")

        initial_prompt = (
            "The user's intent has been decomposed into these blocks:\n"
            f"{json.dumps([b.dict() for b in self.blocks], indent=2, default=json_serial)}\n\n"
            "Please analyze the blocks and execute the necessary actions using the provided tools to fulfill the user's intent. "
            "Start by planning the steps. If a code block exists, use the `execute_code_in_sandbox` tool via the wrapper. "
            "When all tasks are complete, respond with the word TERMINATE."
        )

        # 4. Initiate the chat using the modern API
        # The `run` method is async and we should await it directly.
        await group_chat.run(task=initial_prompt)
