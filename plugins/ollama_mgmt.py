import asyncio
from .base import BaseTool
import ollama # Reuses the existing ollama.py we wrote

class OllamaPsTool(BaseTool):
    name = "ollama_ps"
    description = "Lists the Ollama models currently loaded in memory."
    
    @property
    def parameters(self):
        return {}
        
    async def execute(self) -> str:
        models = await ollama.get_ps()
        if not models:
            return "No models currently loaded."
        return "\\n".join([m['name'] for m in models])

class OllamaPullTool(BaseTool):
    name = "ollama_pull"
    description = "Downloads a new model from the Ollama registry."
    
    @property
    def parameters(self):
        return {
            "model_name": {
                "type": "string",
                "description": "The name of the model to pull (e.g. 'llama3')."
            }
        }
        
    async def execute(self, model_name: str) -> str:
        # We don't stream here because the LLM is waiting for a single string response
        # In a real scenario, this might timeout if the model is large.
        last_status = "Starting..."
        async for progress in ollama.pull_model(model_name):
            if "error" in progress:
                return f"Error pulling model: {progress['error']}"
            last_status = progress.get("status", last_status)
        return f"Finished pulling model. Final status: {last_status}"
