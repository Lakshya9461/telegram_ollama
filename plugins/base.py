from abc import ABC, abstractmethod
from typing import Any, Dict

class BaseTool(ABC):
    """
    Base class for all tools.
    """
    name: str = ""
    description: str = ""
    
    @property
    @abstractmethod
    def parameters(self) -> Dict[str, Any]:
        """
        Returns the JSON schema for the tool parameters.
        """
        pass

    @abstractmethod
    async def execute(self, **kwargs) -> str:
        """
        Executes the tool with the given arguments and returns a string result.
        """
        pass

    def to_ollama_format(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": self.parameters,
                    "required": list(self.parameters.keys()) # default all required for simplicity unless overridden
                }
            }
        }
