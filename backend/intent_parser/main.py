import json
import uuid
from schemas import Block
from llm_client import get_ollama_completion
from intent_parser.prompt import SYSTEM_PROMPT

def parse_intent_to_blocks(intent: str) -> list[Block]:
    """
    Sends the user's intent to a local LLM to be decomposed into
    a list of canvas blocks.
    """
    
    # Combine the system prompt with the user's specific intent
    full_prompt = f"{SYSTEM_PROMPT}\n\nUser Intent: \"{intent}\""
    
    print("Sending prompt to Ollama...")
    
    # Get the structured JSON response from the LLM
    llm_response = get_ollama_completion(full_prompt)
    
    print("Received response from Ollama.")

    if not llm_response or "blocks" not in llm_response:
        print(f"Error: LLM response is invalid or empty. Response: {llm_response}")
        return [
            Block(
                id=f"content_{uuid.uuid4().hex[:6]}",
                type="CONTENT",
                metadata={"title": "Fallback: Could Not Parse Intent"},
                content={"document": f"Original intent: {intent}"}
            )
        ]

    try:
        # Validate and parse the blocks from the response
        blocks_data = llm_response['blocks']
        parsed_blocks = [Block(**block_data) for block_data in blocks_data]
        return parsed_blocks
    except Exception as e:
        print(f"Error parsing blocks from LLM response: {e}")
        return [
            Block(
                id=f"content_{uuid.uuid4().hex[:6]}",
                type="CONTENT",
                metadata={"title": "Fallback: Error Parsing LLM Response"},
                content={"document": f"Original intent: {intent}\n\nRaw LLM Output:\n{llm_response}"}
            )
        ]
