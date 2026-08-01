import asyncio
import os
import sys

# Add project to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from plugins import plugin_manager
import storage
import ollama
import httpx
from config import OLLAMA_URL

async def test_plugins():
    print("--- Testing Plugin Manager ---")
    tools = plugin_manager.get_all_tools_formatted()
    print(f"Loaded {len(tools)} tools:")
    for tool in tools:
        print(f" - {tool['function']['name']}")
    
    # Test a simple tool
    print("\nTesting terminal tool 'echo Hello':")
    res = await plugin_manager.execute_tool("terminal", {"command": "echo Hello"})
    print(f"Result: {res.strip()}")

async def test_storage():
    print("\n--- Testing Storage ---")
    user_id = 999999
    
    # Initial get
    user = await storage.get_user(user_id)
    print(f"Current chat ID: {user['current_chat_id']}")
    
    # Add history
    await storage.add_history(user_id, {"role": "user", "content": "test message"})
    hist = await storage.get_history(user_id)
    print(f"History length: {len(hist)}")
    
    # New chat
    new_chat_id = await storage.new_chat(user_id)
    print(f"Created new chat: {new_chat_id}")
    
    hist2 = await storage.get_history(user_id)
    print(f"New chat history length: {len(hist2)}")
    
async def test_ollama():
    print("\n--- Testing Ollama Connection ---")
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            res = await client.get(f"{OLLAMA_URL}/")
            print("Ollama is reachable!")
            models = await ollama.get_models()
            print(f"Available models: {models}")
    except Exception as e:
        print(f"Ollama not reachable at {OLLAMA_URL}: {e}")

async def main():
    await test_plugins()
    await test_storage()
    await test_ollama()

if __name__ == "__main__":
    asyncio.run(main())
