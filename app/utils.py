import re
import random
import string
from urllib.parse import urlparse
from typing import Optional

def generate_short_code(length: int = 6) -> str:
    """Generate a random alphanumeric short code of specified length"""
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for _ in range(length))

def is_valid_url(url: str) -> bool:
    """Validate if the provided string is a valid URL"""
    if not url:
        return False
    
    # Normalize URL first to handle URLs without schemes
    normalized_url = normalize_url(url)
    
    # Basic URL pattern validation
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    
    if not url_pattern.match(normalized_url):
        return False
    
    try:
        parsed = urlparse(normalized_url)
        return all([parsed.scheme, parsed.netloc])
    except Exception:
        return False

def normalize_url(url: str) -> str:
    """Normalize URL by ensuring it has a scheme"""
    if not url.startswith(('http://', 'https://')):
        return f'https://{url}'
    return url