# imagination_canvas/backend/mcp/tools.py
import os
from mcp.tool_registry import Tool, registry
from sandbox_manager import execute_code_in_sandbox

# --- Tool Definitions ---

def web_search(query: str) -> str:
    """
    Performs a web search using a placeholder.
    In a real implementation, this would call an API like Google Search or Bing.
    """
    print(f"Performing web search for: {query}")
    return f"Search results for '{query}': The capital of France is Paris. The current year is 2026."

def write_to_file(file_path: str, content: str) -> str:
    """
    Writes content to a file in a designated 'workspace' directory.
    """
    workspace_dir = "workspace"
    if not os.path.exists(workspace_dir):
        os.makedirs(workspace_dir)
    
    # Simple security measure to prevent directory traversal
    if ".." in file_path or file_path.startswith("/"):
        return "Error: Invalid file path. Only paths within the workspace are allowed."
        
    full_path = os.path.join(workspace_dir, file_path)
    
    try:
        with open(full_path, "w") as f:
            f.write(content)
        return f"Successfully wrote {len(content)} characters to {file_path}."
    except Exception as e:
        return f"Error writing to file: {e}"


# --- Tool Registration ---

def register_all_tools():
    """Initializes and registers all tools for the MCP."""

    # 1. Sandbox Code Execution Tool
    registry.register(Tool(
        name="execute_code_in_sandbox",
        description="Executes a block of code (e.g., Python, JavaScript) in a secure, isolated sandbox environment and returns the output.",
        func=execute_code_in_sandbox,
        params={
            "code": {"type": "string", "description": "The block of code to execute."},
            "language": {"type": "string", "description": "The programming language of the code (e.g., 'python')."}
        }
    ))

    # 2. Web Search Tool
    registry.register(Tool(
        name="web_search",
        description="Performs a web search to find up-to-date information, facts, or answer questions.",
        func=web_search,
        params={"query": {"type": "string", "description": "The search query."}}
    ))

    # 3. File Writer Tool
    registry.register(Tool(
        name="write_to_file",
        description="Writes or overwrites a file with the given content in the agent's workspace.",
        func=write_to_file,
        params={
            "file_path": {"type": "string", "description": "The name of the file to write to (e.g., 'summary.txt')."},
            "content": {"type": "string", "description": "The text content to write into the file."}
        }
    ))

    print(f"Registered {len(registry.tools)} tools in the MCP registry.")

# Automatically register tools when this module is imported
register_all_tools()

async def query_vector_memory_tool(query: str, top_k: int = 5):
    """
    Performs a semantic search over the project's blocks stored in the vector database.
    Returns a list of top_k most relevant block snippets.
    """
    from ..memory_manager import memory_manager # Deferred import to avoid circular dependency
    results = await memory_manager.query_vector_memory(query, top_k)
    # Format results for agent consumption
    formatted_results = []
    for match in results:
        formatted_results.append({
            "id": match.id,
            "score": match.score,
            "type": match.metadata.get("type"),
            "title": match.metadata.get("title"),
            "content_snippet": match.metadata.get("content_snippet", "") # Add a snippet if available
        })
    return formatted_results

def register_all_tools():
    """Initializes and registers all tools for the MCP."""

    # ... (existing tools)

    # 4. Query Vector Memory Tool
    registry.register(Tool(
        name="query_vector_memory",
        description="Semantically searches the project's memory (stored blocks and context) for relevant information.",
        func=query_vector_memory_tool,
        params={
            "query": {"type": "string", "description": "The natural language query or question for the memory."},
            "top_k": {"type": "integer", "description": "The number of top results to retrieve. Defaults to 5.", "default": 5}
        }
    ))
