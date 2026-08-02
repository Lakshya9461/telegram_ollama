import json
import asyncio
import os
import time
import base64
import psutil
import io
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, constants
from telegram.ext import ContextTypes
import ollama
import storage
from auth import admin_only, public_check
from utils import escape_markdown, split_message
from plugins import plugin_manager

# Supported plain-text extensions (read directly)
TEXT_EXTENSIONS = {
    ".txt", ".md", ".py", ".js", ".ts", ".html", ".css", ".json",
    ".yaml", ".yml", ".xml", ".csv", ".sh", ".bat", ".log",
    ".java", ".c", ".cpp", ".h", ".rs", ".go", ".rb", ".php",
    ".toml", ".ini", ".cfg", ".env", ".sql",
}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
MAX_FILE_CHARS = 30_000  # ~7-8k tokens, safe for most models


async def extract_file_content(path: str, file_name: str) -> tuple[str | None, str | None, str]:
    """
    Returns (text_content, base64_image, mode)
    mode is one of: 'text', 'image', 'pdf', 'unsupported'
    """
    ext = os.path.splitext(file_name)[1].lower()

    if ext in IMAGE_EXTENSIONS:
        with open(path, "rb") as f:
            encoded = base64.b64encode(f.read()).decode("utf-8")
        return None, encoded, "image"

    if ext == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(path)
            pages_text = []
            for page in reader.pages:
                pages_text.append(page.extract_text() or "")
            text = "\n".join(pages_text)
            if len(text) > MAX_FILE_CHARS:
                text = text[:MAX_FILE_CHARS] + "\n\n...[content truncated]"
            return text, None, "pdf"
        except Exception as e:
            return None, None, f"error:{e}"

    if ext in TEXT_EXTENSIONS:
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                text = f.read()
            if len(text) > MAX_FILE_CHARS:
                text = text[:MAX_FILE_CHARS] + "\n\n...[content truncated]"
            return text, None, "text"
        except Exception as e:
            return None, None, f"error:{e}"

    return None, None, "unsupported"

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ----------------- Base Commands -----------------
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    await storage.get_user(user_id) 
    await update.message.reply_text("🤖 Hello! I am your AI Assistant.\\nType /help to see what I can do.", parse_mode=constants.ParseMode.MARKDOWN_V2)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "📚 *Assistant Commands:*\n"
        "/current \\- Show current model\n"
        "/models \\- List available models\n"
        "/config \\- Interactive configuration\n"
        "/stats \\- Show performance & token stats\n"
        "\n*Chat Management:*\n"
        "/newchat \\- Start a new conversation\n"
        "/chatlist \\- List all conversations\n"
        "/switch `<id>` \\- Switch conversation\n"
        "/persona `<prompt>` \\- Set persona/system prompt\n"
    )
    await update.message.reply_text(help_text, parse_mode=constants.ParseMode.MARKDOWN_V2)

# ----------------- Chat Management -----------------
@public_check
async def newchat_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_id = await storage.new_chat(user_id)
    await update.message.reply_text(f"🆕 Started new chat: `{chat_id}`", parse_mode=constants.ParseMode.MARKDOWN_V2)

@public_check
async def chatlist_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_data = await storage.get_user(user_id)
    chats = user_data.get("chats", {})
    curr = user_data.get("current_chat_id")
    
    text = "*Your Conversations:*\n"
    for cid, history in chats.items():
        prefix = "🟢" if cid == curr else "⚪"
        text += f"{prefix} `{cid}` \\({len(history)} msgs\\)\n"
    await update.message.reply_text(text, parse_mode=constants.ParseMode.MARKDOWN_V2)

@public_check
async def switch_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Please provide a chat ID.")
        return
    user_id = update.effective_user.id
    target_id = context.args[0]
    success = await storage.switch_chat(user_id, target_id)
    if success:
        await update.message.reply_text(f"✅ Switched to chat `{target_id}`", parse_mode=constants.ParseMode.MARKDOWN_V2)
    else:
        await update.message.reply_text("❌ Chat not found.")

@admin_only
async def persona_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not context.args:
        user_data = await storage.get_user(user_id)
        current = user_data.get("system_prompt", "None")
        await update.message.reply_text(f"Current Persona:\n`{escape_markdown(current)}`", parse_mode=constants.ParseMode.MARKDOWN_V2)
        return
    
    new_system = " ".join(context.args)
    await storage.update_user(user_id, {"system_prompt": new_system})
    await update.message.reply_text("✅ Persona updated.")

# ----------------- Configuration & Stats -----------------
@admin_only
async def config_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = await storage.get_user(user_id)
    
    keyboard = [
        [InlineKeyboardButton(f"Temp: {user['temperature']}", callback_data="config:temp"),
         InlineKeyboardButton(f"Top P: {user['top_p']}", callback_data="config:top_p")],
        [InlineKeyboardButton(f"Context: {user['context']}", callback_data="config:context"),
         InlineKeyboardButton(f"Repeat: {user['repeat']}", callback_data="config:repeat")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("⚙️ *Configuration*\nTap to adjust (Feature stub - in real app, this prompts for input)", reply_markup=reply_markup, parse_mode=constants.ParseMode.MARKDOWN_V2)

@public_check
async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = await storage.get_user(user_id)
    history = await storage.get_history(user_id)
    
    num_messages = len(history)
    estimated_tokens = int(sum(len(str(m.get('content', '')).split()) for m in history) * 1.3)
    
    process = psutil.Process(os.getpid())
    mem_info = process.memory_info().rss / 1024 / 1024 # MB
    
    text = (
        f"📊 *Stats*\n"
        f"Model: `{escape_markdown(user['model'])}`\n"
        f"Messages: {num_messages}\n"
        f"Est. Tokens: {estimated_tokens}\n"
        f"Bot RAM: {mem_info:.2f} MB\n"
    )
    await update.message.reply_text(text, parse_mode=constants.ParseMode.MARKDOWN_V2)

# ----------------- Model Selection -----------------
@public_check
async def models_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_data = await storage.get_user(user_id)
    current_model = user_data['model']
    
    models = await ollama.get_models()
    if not models:
        await update.message.reply_text("No models found or Ollama is offline.")
        return

    keyboard = []
    text_lines = ["*Installed Models:*"]
    for m in models:
        prefix = "🟢" if m == current_model else "⚪"
        text_lines.append(f"{prefix} `{escape_markdown(m)}`")
        keyboard.append([InlineKeyboardButton(f"{prefix} {m}", callback_data=f"setmodel:{m}")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("\n".join(text_lines), reply_markup=reply_markup, parse_mode=constants.ParseMode.MARKDOWN_V2)

async def model_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    if data.startswith("setmodel:"):
        model_name = data.split(":", 1)[1]
        user_id = update.effective_user.id
        user_data = await storage.get_user(user_id)
        old_model = user_data['model']
        await storage.update_user(user_id, {"model": model_name})
        
        text = f"✅ *Switched model*\n\nOld:\n`{escape_markdown(old_model)}`\n\nNew:\n`{escape_markdown(model_name)}`"
        await query.edit_message_text(text=text, parse_mode=constants.ParseMode.MARKDOWN_V2)

@public_check
async def current_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_data = await storage.get_user(user_id)
    await update.message.reply_text(f"Current Model:\n`{escape_markdown(user_data['model'])}`", parse_mode=constants.ParseMode.MARKDOWN_V2)

# ----------------- File Handling -----------------
async def _analyse_with_ollama(update: Update, user_id: int, user_data: dict, messages_to_add: list, prompt: str, status_msg):
    """Shared helper: injects messages into history then calls Ollama."""
    for msg in messages_to_add:
        await storage.add_history(user_id, msg)

    model = user_data.get("model")
    if not model:
        await status_msg.edit_text("❌ No active model selected. Use /models to pick one.")
        return

    sys_prompt = user_data.get("system_prompt")
    messages = []
    if sys_prompt:
        messages.append({"role": "system", "content": sys_prompt})
    messages.extend(await storage.get_history(user_id))

    options = {
        "temperature": user_data.get("temperature", 0.7),
        "top_p": user_data.get("top_p", 0.9),
        "num_ctx": user_data.get("context", 8192),
        "repeat_penalty": user_data.get("repeat", 1.1),
    }

    response_data = await ollama.generate_chat_sync(model, messages, options)
    if "error" in response_data:
        await status_msg.edit_text(f"❌ Ollama error: {response_data['error']}")
        return

    full_response = response_data.get("message", {}).get("content", "").strip() or "*[No response]*"
    await storage.add_history(user_id, {"role": "assistant", "content": full_response})

    chunks = split_message(full_response)
    for i, chunk in enumerate(chunks):
        if i == 0:
            try:
                await status_msg.edit_text(escape_markdown(chunk), parse_mode=constants.ParseMode.MARKDOWN_V2)
            except Exception:
                await status_msg.edit_text(chunk)
        else:
            try:
                await update.message.reply_text(escape_markdown(chunk), parse_mode=constants.ParseMode.MARKDOWN_V2)
            except Exception:
                await update.message.reply_text(chunk)


@public_check
async def document_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    doc = update.message.document
    file_name = doc.file_name or "unknown_file"
    file_size_mb = doc.file_size / (1024 * 1024)
    user_id = update.effective_user.id
    caption = update.message.caption  # user's optional caption / question

    if file_size_mb > 20:
        await update.message.reply_text("❌ File is too large (max 20 MB).")
        return

    status_msg = await update.message.reply_text(
        f"📥 Downloading `{escape_markdown(file_name)}`…",
        parse_mode=constants.ParseMode.MARKDOWN_V2,
    )

    new_file = await context.bot.get_file(doc.file_id)
    path = os.path.join(UPLOAD_DIR, file_name)
    await new_file.download_to_drive(path)

    text_content, img_b64, mode = await extract_file_content(path, file_name)

    if mode == "unsupported":
        await status_msg.edit_text(
            f"📁 Saved `{escape_markdown(file_name)}` \({file_size_mb:.2f} MB\)\n"
            f"⚠️ This file type cannot be read directly\. Send me a message and I'll help you another way\.",
            parse_mode=constants.ParseMode.MARKDOWN_V2,
        )
        return

    if mode.startswith("error"):
        await status_msg.edit_text(f"❌ Could not read file: {mode.split(':', 1)[-1]}")
        return

    user_data = await storage.get_user(user_id)
    await status_msg.edit_text("🤖 Analysing file…", parse_mode=constants.ParseMode.MARKDOWN_V2)
    await update.message.chat.send_action(action=constants.ChatAction.TYPING)

    if mode == "image":
        prompt = caption or "Please describe this image in detail."
        msgs = [{"role": "user", "content": prompt, "images": [img_b64]}]
    else:
        type_label = "PDF" if mode == "pdf" else "file"
        prompt = caption or f"Please analyse this {type_label} and provide a clear summary."
        file_block = f"[{type_label.upper()}: {file_name}]\n\n{text_content}"
        msgs = [{"role": "user", "content": f"{file_block}\n\n{prompt}"}]

    await _analyse_with_ollama(update, user_id, user_data, msgs, prompt, status_msg)


@public_check
async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo = update.message.photo[-1]  # highest resolution
    user_id = update.effective_user.id
    caption = update.message.caption

    status_msg = await update.message.reply_text("🖼️ Receiving image…")

    new_file = await context.bot.get_file(photo.file_id)
    path = os.path.join(UPLOAD_DIR, f"{photo.file_id}.jpg")
    await new_file.download_to_drive(path)

    with open(path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("utf-8")

    user_data = await storage.get_user(user_id)
    await status_msg.edit_text("🤖 Analysing image…")
    await update.message.chat.send_action(action=constants.ChatAction.TYPING)

    prompt = caption or "Please describe this image in detail."
    msgs = [{"role": "user", "content": prompt, "images": [encoded]}]
    await _analyse_with_ollama(update, user_id, user_data, msgs, prompt, status_msg)

# ----------------- Agent Router (Message Handling) -----------------
@public_check
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return
    
    user_text = update.message.text
    user_id = update.effective_user.id
    user_data = await storage.get_user(user_id)
    
    await update.message.chat.send_action(action=constants.ChatAction.TYPING)
    
    model = user_data.get("model")
    if not model:
        await update.message.reply_text("No active model selected.")
        return
        
    await storage.add_history(user_id, {"role": "user", "content": user_text})
    
    sys_prompt = user_data.get("system_prompt")
    messages = []
    if sys_prompt:
        messages.append({"role": "system", "content": sys_prompt})
        
    messages.extend(await storage.get_history(user_id))
    
    options = {
        "temperature": user_data.get("temperature", 0.7),
        "top_p": user_data.get("top_p", 0.9),
        "num_ctx": user_data.get("context", 8192),
        "repeat_penalty": user_data.get("repeat", 1.1)
    }
    
    tools = plugin_manager.get_all_tools_formatted()
    
    reply_msg = await update.message.reply_text("🤖 Thinking...", parse_mode=constants.ParseMode.MARKDOWN_V2)
    
    # We will use sync (non-streaming) for the agent loop to make tool parsing reliable.
    # In a full implementation, we'd parse stream chunks.
    max_loops = 5
    loop_count = 0
    
    while loop_count < max_loops:
        loop_count += 1
        
        response_data = await ollama.generate_chat_sync(model, messages, options, tools)
        
        if "error" in response_data:
            await reply_msg.edit_text(f"❌ Error: {response_data['error']}")
            return
            
        message = response_data.get("message", {})
        messages.append(message)
        
        if "tool_calls" in message and message["tool_calls"]:
            await reply_msg.edit_text("🔧 Executing tools...", parse_mode=constants.ParseMode.MARKDOWN_V2)
            
            for tool_call in message["tool_calls"]:
                func = tool_call.get("function", {})
                name = func.get("name")
                args = func.get("arguments", {})
                
                await update.message.chat.send_action(action=constants.ChatAction.TYPING)
                
                # Execute tool
                result = await plugin_manager.execute_tool(name, args)
                messages.append({
                    "role": "tool",
                    "content": result,
                    "name": name
                })
        else:
            # Final text response
            full_response = message.get("content", "")
            if not full_response.strip():
                full_response = "*[No textual response]*"
                
            chunks = split_message(full_response)
            for i, chunk in enumerate(chunks):
                if i == 0:
                    try:
                        await reply_msg.edit_text(escape_markdown(chunk), parse_mode=constants.ParseMode.MARKDOWN_V2)
                    except Exception:
                        await reply_msg.edit_text(chunk)
                else:
                    await update.message.reply_text(escape_markdown(chunk), parse_mode=constants.ParseMode.MARKDOWN_V2)
            
            await storage.add_history(user_id, {"role": "assistant", "content": full_response})
            break
            
    if loop_count >= max_loops:
        await update.message.reply_text("⚠️ Reached maximum tool execution loops.")
