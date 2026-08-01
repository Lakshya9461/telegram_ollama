import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Telegram
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN is missing in the environment.")

try:
    ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
except ValueError:
    ADMIN_ID = 0

ALLOW_PUBLIC = os.getenv("ALLOW_PUBLIC", "false").lower() == "true"

# Ollama
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "qwen3.5:latest")
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "600"))

# Bot Behavior
MAX_HISTORY = int(os.getenv("MAX_HISTORY", "20"))

# File paths
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
LOGS_DIR = os.path.join(os.path.dirname(__file__), "logs")

# Ensure directories exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(LOGS_DIR, exist_ok=True)

USERS_FILE = os.path.join(DATA_DIR, "users.json")
