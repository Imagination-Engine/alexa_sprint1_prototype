import ollama
import json

def get_ollama_completion(prompt: str, model: str = 'mistral'):
    """
    Sends a prompt to the Ollama server and gets a completion.
    """
    try:
        response = ollama.chat(
            model=model,
            messages=[{'role': 'user', 'content': prompt}],
            format='json'
        )
        # The 'ollama' library automatically parses the JSON response
        # when format='json' is used. The content is in response['message']['content']
        # and should be a JSON string.
        return json.loads(response['message']['content'])
    except Exception as e:
        print(f"Error connecting to Ollama: {e}")
        # In case of an error (e.g., server not running), return a specific error structure
        return {"error": str(e)}
