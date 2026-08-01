from functools import wraps
from telegram import Update
from telegram.ext import ContextTypes
from config import ADMIN_ID, ALLOW_PUBLIC

def admin_only(func):
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        user_id = update.effective_user.id if update.effective_user else 0
        if ADMIN_ID and user_id != ADMIN_ID:
            await update.message.reply_text("🚫 You do not have permission to use this command.")
            return
        return await func(update, context, *args, **kwargs)
    return wrapper

def public_check(func):
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        user_id = update.effective_user.id if update.effective_user else 0
        if not ALLOW_PUBLIC and ADMIN_ID and user_id != ADMIN_ID:
            await update.message.reply_text("🚫 This bot is currently private.")
            return
        return await func(update, context, *args, **kwargs)
    return wrapper
