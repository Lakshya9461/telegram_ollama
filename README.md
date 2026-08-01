# Telegram Ollama Assistant

Turn your local Ollama setup into a fully autonomous, multi-modal Personal AI Assistant accessible via Telegram! 

This bot isn't just a simple chat interface—it features an **Autonomous Agent Router** that can execute local shell commands, manage files, read documents, and handle multiple conversational threads simultaneously.

---

## 🌟 Key Features

1. **Autonomous Tool Calling**: Tell the bot to "Check my docker containers" or "Read the README file," and the AI will automatically invoke the `terminal` or `filesystem` plugins to fulfill your request.
2. **Auto-Discovering Plugins**: Easily add new capabilities! Just drop a Python file in the `plugins/` folder, and the bot instantly learns how to use it.
3. **Multi-Chat Management**: Seamlessly switch between different isolated conversations (`/newchat`, `/chatlist`, `/switch`), just like ChatGPT.
4. **File & Vision Support**: Send PDFs, Code files, or Photos directly to the bot. If your active model supports vision (like `llava`), it can see the images!
5. **Real-Time Streaming**: Watch the AI type out its response in Telegram without waiting.

---

## 🚀 Installation & Setup Guide

### 1. Prerequisites
- [Ollama](https://ollama.com/) installed and running on your local machine.
- A Telegram Bot Token. 
  - *To get one: Open Telegram, search for [@BotFather](https://t.me/BotFather), send `/newbot`, follow the steps, and copy the HTTP API token.*
- Your Telegram User ID.
  - *To get one: Search for [@userinfobot](https://t.me/userinfobot) on Telegram and send it a message. It will reply with your numeric ID.*

### 2. Get the Code
Clone this repository to your machine:
```bash
git clone <repository_url>
cd telegram-ollama
```

### 3. Configure the Environment
Copy the example environment file and open it:
```bash
cp .env.example .env
```
Edit the `.env` file with your details:
- `BOT_TOKEN=your_token_from_botfather`
- `ADMIN_ID=your_numeric_telegram_id`
- `ALLOW_PUBLIC=false` *(Keeps your bot private to just you)*

> **Running Ollama Locally + Bot in Docker?**
> If you are running Ollama directly on your host machine (Windows/Mac/Linux) but want to run this bot in a Docker container, change your `.env` URL to:
> `OLLAMA_URL=http://host.docker.internal:11434`

### 4. Start the Bot (Docker Method - Recommended)
Since the bot executes terminal commands and handles files, running it inside Docker is recommended for safety and easy deployment.

Make sure you have Docker installed, then run:
```bash
docker-compose up -d
```
That's it! The bot is now running in the background.

### 5. Start the Bot (Python Method)
If you prefer to run it natively without Docker:
```bash
# 1. Create a virtual environment
python -m venv venv

# 2. Activate it
# On Windows: venv\Scripts\activate
# On Mac/Linux: source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the bot
python bot.py
```

---

## 🎮 How to Use Your Assistant

Open Telegram and send `/start` to your bot.

### Managing Models
Instead of typing complex commands, simply type:
- `/models` — This opens an **interactive keyboard UI** where you can tap a button to seamlessly swap between your downloaded Ollama models.

### Managing Conversations
- `/newchat` — Starts a completely fresh conversation context.
- `/chatlist` — Lists all your active chats.
- `/switch <chat_id>` — Jump back to a previous conversation.
- `/persona You are an expert python coder` — Instantly changes the AI's system prompt for the current chat.

### Using Tools (Autonomous Agent)
You don't need to learn any specific slash commands for tools. Just talk to the AI naturally! 
- *"What files are in the current directory?"* 
- *"Pull the `gemma:2b` model for me."* 
- *"Run a ping to google.com."* 

The Agent Router will automatically determine which plugin to use, execute it locally, and summarize the results for you.

### Sending Files
- **Photos:** Take a picture or send an image from your gallery. The bot will save it, and if your active model is a vision model (like `llava` or `moondream`), it will be able to answer questions about the image.
- **Documents:** Send a text file or PDF, and the bot will save it into the `uploads/` directory on your server.

### Bot Health & Settings
- `/stats` — View live metrics including tokens processed, the active model, and the bot's memory usage.
- `/config` — Opens the interactive settings menu to adjust parameters like Temperature and Context Size.
