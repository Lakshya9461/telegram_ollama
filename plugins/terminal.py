import asyncio
from .base import BaseTool

class TerminalTool(BaseTool):
    name = "terminal"
    description = "Executes a shell command on the host system. Use this to run git, docker, python, or generic bash/powershell commands."
    
    @property
    def parameters(self):
        return {
            "command": {
                "type": "string",
                "description": "The command line string to execute."
            }
        }
        
    async def execute(self, command: str) -> str:
        try:
            # We use asyncio.create_subprocess_shell to run it async
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            
            output = ""
            if stdout:
                output += stdout.decode('utf-8', errors='replace')
            if stderr:
                output += "\nError Output:\n" + stderr.decode('utf-8', errors='replace')
                
            if not output.strip():
                return f"Command executed successfully (exit code {process.returncode}) with no output."
                
            # Truncate if output is extremely long to avoid crashing the LLM context
            if len(output) > 4000:
                output = output[:4000] + "... (truncated)"
                
            return output
            
        except Exception as e:
            return f"Failed to execute command: {str(e)}"
