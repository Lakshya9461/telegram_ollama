FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . .

# Ensure data and logs directories exist
RUN mkdir -p data logs

# Run the bot
CMD ["python", "bot.py"]
