import json
import os
import aiofiles
import uuid
from config import USERS_FILE, DEFAULT_MODEL, MAX_HISTORY

async def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    try:
        async with aiofiles.open(USERS_FILE, 'r', encoding='utf-8') as f:
            content = await f.read()
            return json.loads(content) if content else {}
    except Exception as e:
        print(f"Error loading users: {e}")
        return {}

async def save_users(users_data):
    try:
        async with aiofiles.open(USERS_FILE, 'w', encoding='utf-8') as f:
            await f.write(json.dumps(users_data, indent=4))
    except Exception as e:
        print(f"Error saving users: {e}")

async def get_user(user_id: int):
    users = await load_users()
    str_id = str(user_id)
    if str_id not in users:
        users[str_id] = {
            "model": DEFAULT_MODEL,
            "temperature": 0.7,
            "top_p": 0.9,
            "context": 8192,
            "repeat": 1.1,
            "system_prompt": "",
            "current_chat_id": "default",
            "chats": {
                "default": []
            }
        }
        await save_users(users)
        return users[str_id]
    
    # Migration for old schema
    user = users[str_id]
    if "chats" not in user:
        old_history = user.pop("history", [])
        user["chats"] = {"default": old_history}
        user["current_chat_id"] = "default"
        await save_users(users)
        
    return user

async def update_user(user_id: int, updates: dict):
    users = await load_users()
    str_id = str(user_id)
    if str_id not in users:
        await get_user(user_id)
        users = await load_users()
    
    users[str_id].update(updates)
    await save_users(users)

async def add_history(user_id: int, message: dict):
    # message could be {"role": "user", "content": "hello"} or with images etc
    users = await load_users()
    str_id = str(user_id)
    if str_id not in users:
        await get_user(user_id)
        users = await load_users()
    
    user = users[str_id]
    chat_id = user.get("current_chat_id", "default")
    if chat_id not in user["chats"]:
        user["chats"][chat_id] = []
        
    history = user["chats"][chat_id]
    history.append(message)
    
    # Trim history (pair based approx)
    if len(history) > MAX_HISTORY * 2: 
        user["chats"][chat_id] = history[-(MAX_HISTORY * 2):]
        
    await save_users(users)

async def clear_history(user_id: int):
    users = await load_users()
    str_id = str(user_id)
    if str_id in users:
        chat_id = users[str_id].get("current_chat_id", "default")
        users[str_id]["chats"][chat_id] = []
        await save_users(users)

async def new_chat(user_id: int) -> str:
    users = await load_users()
    str_id = str(user_id)
    if str_id not in users:
        await get_user(user_id)
        users = await load_users()
        
    new_id = str(uuid.uuid4())[:8]
    users[str_id]["chats"][new_id] = []
    users[str_id]["current_chat_id"] = new_id
    await save_users(users)
    return new_id

async def switch_chat(user_id: int, chat_id: str) -> bool:
    users = await load_users()
    str_id = str(user_id)
    if str_id in users and chat_id in users[str_id]["chats"]:
        users[str_id]["current_chat_id"] = chat_id
        await save_users(users)
        return True
    return False

async def get_history(user_id: int) -> list:
    user = await get_user(user_id)
    chat_id = user.get("current_chat_id", "default")
    return user["chats"].get(chat_id, [])
