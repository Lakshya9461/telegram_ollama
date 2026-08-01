import json
import httpx
from config import OLLAMA_URL, REQUEST_TIMEOUT
import asyncio

async def get_models():
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.get(f"{OLLAMA_URL}/api/tags")
            response.raise_for_status()
            data = response.json()
            return [model['name'] for model in data.get('models', [])]
        except Exception as e:
            print(f"Error fetching models: {e}")
            return []

async def show_model(model_name: str):
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.post(f"{OLLAMA_URL}/api/show", json={"name": model_name})
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}

async def pull_model(model_name: str):
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        try:
            async with client.stream("POST", f"{OLLAMA_URL}/api/pull", json={"name": model_name}) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line:
                        data = json.loads(line)
                        yield data
        except Exception as e:
            yield {"error": str(e)}

async def delete_model(model_name: str):
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.request("DELETE", f"{OLLAMA_URL}/api/delete", json={"name": model_name})
            response.raise_for_status()
            return True
        except Exception as e:
            print(f"Error deleting model: {e}")
            return False

async def stop_model(model_name: str):
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.post(
                f"{OLLAMA_URL}/api/generate", 
                json={"model": model_name, "keep_alive": 0}
            )
            response.raise_for_status()
            return True
        except Exception as e:
            print(f"Error stopping model: {e}")
            return False

async def generate_chat_stream(model: str, messages: list, options: dict, tools: list = None):
    payload = {
        "model": model,
        "messages": messages,
        "options": options,
        "stream": True
    }
    
    if tools:
        payload["tools"] = tools
        # When using tools, streaming can be tricky depending on the Ollama version.
        # But we will leave it as stream=True and handle the tool_calls in the chunks.
    
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        try:
            async with client.stream("POST", f"{OLLAMA_URL}/api/chat", json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line:
                        try:
                            data = json.loads(line)
                            yield data
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            yield {"error": str(e)}

async def generate_chat_sync(model: str, messages: list, options: dict, tools: list = None):
    # Non-streaming version, often more reliable for tool calling in some LLMs
    payload = {
        "model": model,
        "messages": messages,
        "options": options,
        "stream": False
    }
    
    if tools:
        payload["tools"] = tools
        
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        try:
            response = await client.post(f"{OLLAMA_URL}/api/chat", json=payload)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}

async def get_ps():
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.get(f"{OLLAMA_URL}/api/ps")
            if response.status_code == 200:
                return response.json().get('models', [])
            return []
        except Exception as e:
            print(f"Error getting ps: {e}")
            return []
