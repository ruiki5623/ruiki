"""Recognize explicit typed requests for a YouTube music search."""
import re
import unicodedata
from urllib.parse import urlencode

from .desktop import MAX_QUERY, YOUTUBE


def music_search(text):
    text = unicodedata.normalize('NFC', text.strip())
    if len(text) > MAX_QUERY or any(ord(char) < 32 for char in text):
        return None
    match = re.fullmatch(
        r'(?:(?:ruiki(?: ơi)?)[, ]+)?(?:(?:hãy|làm ơn) +)?'
        r'(?:mở|phát|bật|tìm) +(?:(?:giúp|cho|giùm|dùm)(?: +tôi| +mình| +em)? +)*'
        r'(?:bài hát|bài nhạc|nhạc|bài) +(.+)', text, re.IGNORECASE)
    if not match:
        return None
    query = re.sub(r' +(?:trên youtube|cho tôi|cho mình|đi|nhé|được không)[?.!]*$',
                   '', match[1], flags=re.IGNORECASE)
    query = query.strip(' "?!')
    if query:
        return YOUTUBE + 'results?' + urlencode({'search_query': query})
