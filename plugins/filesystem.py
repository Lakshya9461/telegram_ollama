import os
from .base import BaseTool

class ReadFileTool(BaseTool):
    name = "read_file"
    description = "Reads the contents of a file."
    
    @property
    def parameters(self):
        return {
            "path": {
                "type": "string",
                "description": "Absolute or relative path to the file."
            }
        }
        
    async def execute(self, path: str) -> str:
        try:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
                if len(content) > 4000:
                    return content[:4000] + "... (truncated)"
                return content
        except Exception as e:
            return f"Failed to read file: {e}"

class ListDirTool(BaseTool):
    name = "list_dir"
    description = "Lists files and directories in a given path."
    
    @property
    def parameters(self):
        return {
            "path": {
                "type": "string",
                "description": "Path to the directory."
            }
        }
        
    async def execute(self, path: str) -> str:
        try:
            items = os.listdir(path)
            return "\\n".join(items)
        except Exception as e:
            return f"Failed to list directory: {e}"
