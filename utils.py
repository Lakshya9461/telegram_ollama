import re

def escape_markdown(text: str) -> str:
    """
    Escapes text for Telegram's MarkdownV2.
    """
    # Escape characters that Telegram requires escaping but are common in normal text.
    text = re.sub(r'([\.!\-\+=|{}])', r'\\\1', text)
    return text

def split_message(text: str, max_length: int = 4000) -> list:
    """
    Splits a long message into chunks of max_length without breaking markdown formatting 
    if possible, but for simplicity we split by lines or chunks.
    """
    if len(text) <= max_length:
        return [text]
        
    chunks = []
    while len(text) > max_length:
        # Try to find a good breaking point (newline)
        break_point = text.rfind('\n', 0, max_length)
        if break_point == -1:
            break_point = max_length
            
        chunks.append(text[:break_point])
        text = text[break_point:].lstrip()
        
    if text:
        chunks.append(text)
        
    return chunks
