import httpx
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS
from .base import BaseTool

class WebSearchTool(BaseTool):
    name = "web_search"
    description = "Searches the internet for real-time information using DuckDuckGo. Returns the top search results."
    
    @property
    def parameters(self):
        return {
            "query": {
                "type": "string",
                "description": "The search query to look up on the internet."
            },
            "max_results": {
                "type": "integer",
                "description": "Optional maximum number of results to return (default 5)."
            }
        }
        
    async def execute(self, query: str, max_results: int = 5) -> str:
        try:
            results = DDGS().text(query, max_results=max_results)
            if not results:
                return "No results found."
                
            formatted = []
            for r in results:
                formatted.append(f"Title: {r.get('title')}\nLink: {r.get('href')}\nSummary: {r.get('body')}\n")
                
            return "\n".join(formatted)
        except Exception as e:
            return f"Failed to perform web search: {e}"

class FetchUrlTool(BaseTool):
    name = "fetch_url"
    description = "Fetches the text content of a given URL. Useful for reading articles or documentation."
    
    @property
    def parameters(self):
        return {
            "url": {
                "type": "string",
                "description": "The full HTTP/HTTPS URL to fetch."
            }
        }
        
    async def execute(self, url: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
                # Basic headers to avoid some simple blocks
                headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                
                # Parse HTML and extract text
                soup = BeautifulSoup(response.text, "html.parser")
                
                # Remove scripts and styles
                for script in soup(["script", "style", "nav", "footer", "header"]):
                    script.decompose()
                    
                text = soup.get_text(separator=' ', strip=True)
                
                # Truncate if too long (Ollama context limits)
                if len(text) > 8000:
                    text = text[:8000] + "\n... (content truncated)"
                    
                return text
        except Exception as e:
            return f"Failed to fetch URL: {e}"
