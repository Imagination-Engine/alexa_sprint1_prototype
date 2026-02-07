# imagination_canvas/backend/mcp/server.py
from fastapi import APIRouter, HTTPException, Body
from .tool_registry import registry, ToolInput
import inspect

router = APIRouter(
    prefix="/mcp",
    tags=["MCP (Model Context Protocol)"]
)

@router.get("/tools")
async def discover_tools():
    """
    Returns a list of all available tools that agents can use.
    """
    return {"tools": registry.list_tools()}

@router.post("/execute")
async def execute_tool(tool_input: ToolInput):
    """
    Executes a registered tool by name with the given arguments.
    """
    tool = registry.get_tool(tool_input.tool_name)
    if not tool:
        raise HTTPException(status_code=404, detail=f"Tool '{tool_input.tool_name}' not found.")

    try:
        # Check if the tool function is async
        if inspect.iscoroutinefunction(tool.func):
            result = await tool.func(**tool_input.arguments)
        else:
            result = tool.func(**tool_input.arguments)
            
        return {"result": result}
    except TypeError as e:
        raise HTTPException(status_code=400, detail=f"Invalid arguments for tool '{tool_input.tool_name}': {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred while executing tool '{tool_input.tool_name}': {e}")
