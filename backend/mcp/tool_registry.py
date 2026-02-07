# imagination_canvas/backend/mcp/tool_registry.py
from typing import Callable, Dict, Any, List
import pydantic

class ToolInput(pydantic.BaseModel):
    """Schema for executing a tool."""
    tool_name: str
    arguments: Dict[str, Any]

class Tool:
    """A class to define a tool for the MCP."""
    def __init__(self, name: str, description: str, func: Callable, params: Dict[str, Any] = None):
        self.name = name
        self.description = description
        self.func = func
        self.params = params or {}

    def get_schema(self) -> Dict[str, Any]:
        """Returns the JSON schema for the tool's public-facing interface."""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": {
                "type": "object",
                "properties": self.params,
                "required": list(self.params.keys()),
            },
        }

class ToolRegistry:
    """A singleton registry for all available tools."""
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ToolRegistry, cls).__new__(cls)
            cls._instance.tools: Dict[str, Tool] = {}
        return cls._instance

    def register(self, tool: Tool):
        """Registers a tool, making it available for discovery and execution."""
        if tool.name in self.tools:
            print(f"Warning: Tool '{tool.name}' is being overwritten.")
        self.tools[tool.name] = tool

    def get_tool(self, name: str) -> Tool | None:
        """Retrieves a tool by its name."""
        return self.tools.get(name)

    def list_tools(self) -> List[Dict[str, Any]]:
        """Lists the schemas of all registered tools."""
        return [tool.get_schema() for tool in self.tools.values()]

# Create a singleton instance of the registry
registry = ToolRegistry()
