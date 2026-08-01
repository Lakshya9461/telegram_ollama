import importlib
import pkgutil
import inspect
from .base import BaseTool
import os

class PluginManager:
    def __init__(self):
        self.tools = {}
        
    def discover_plugins(self):
        plugins_dir = os.path.dirname(__file__)
        for _, module_name, _ in pkgutil.iter_modules([plugins_dir]):
            if module_name == "base":
                continue
            module = importlib.import_module(f"plugins.{module_name}")
            for name, obj in inspect.getmembers(module, inspect.isclass):
                if issubclass(obj, BaseTool) and obj is not BaseTool:
                    tool_instance = obj()
                    if tool_instance.name:
                        self.tools[tool_instance.name] = tool_instance
                        print(f"Loaded tool: {tool_instance.name}")

    def get_all_tools_formatted(self):
        return [tool.to_ollama_format() for tool in self.tools.values()]
        
    async def execute_tool(self, name: str, kwargs: dict) -> str:
        if name in self.tools:
            try:
                result = await self.tools[name].execute(**kwargs)
                return str(result)
            except Exception as e:
                return f"Error executing tool {name}: {str(e)}"
        return f"Tool {name} not found."

plugin_manager = PluginManager()
plugin_manager.discover_plugins()
