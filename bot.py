import logging
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from config import BOT_TOKEN
import handlers

import os

# Configure logging
LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

import sys

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, "bot.log"), encoding="utf-8"),
        logging.StreamHandler(stream=open(sys.stdout.fileno(), mode='w', encoding='utf-8', closefd=False))
    ]
)
logger = logging.getLogger(__name__)

def main():
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN is missing. Please check your .env file.")
        return

    logger.info("Starting Telegram Ollama Assistant...")
    
    application = Application.builder().token(BOT_TOKEN).build()

    # Base Commands
    application.add_handler(CommandHandler("start", handlers.start_command))
    application.add_handler(CommandHandler("help", handlers.help_command))
    
    # Model Selection
    application.add_handler(CommandHandler("current", handlers.current_command))
    application.add_handler(CommandHandler("models", handlers.models_command))
    application.add_handler(CallbackQueryHandler(handlers.model_callback, pattern="^setmodel:"))
    
    # Configuration & Stats
    application.add_handler(CommandHandler("config", handlers.config_command))
    application.add_handler(CommandHandler("stats", handlers.stats_command))
    
    # Chat Management
    application.add_handler(CommandHandler("newchat", handlers.newchat_command))
    application.add_handler(CommandHandler("chatlist", handlers.chatlist_command))
    application.add_handler(CommandHandler("switch", handlers.switch_command))
    application.add_handler(CommandHandler("persona", handlers.persona_command))
    
    # Message Handlers
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.handle_message))
    application.add_handler(MessageHandler(filters.Document.ALL, handlers.document_handler))
    application.add_handler(MessageHandler(filters.PHOTO, handlers.photo_handler))

    # Error Handler
    async def error_handler(update, context):
        logger.error(msg="Exception while handling an update:", exc_info=context.error)

    application.add_error_handler(error_handler)

    # Start the Bot
    application.run_polling()

if __name__ == "__main__":
    main()
