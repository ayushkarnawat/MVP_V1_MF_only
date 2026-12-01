import hashlib
import hmac
import ipaddress
import re

from app.config import settings


def hash_code(code: str) -> str:
    return hmac.new(settings.admin_hash_pepper.encode(), code.encode(), hashlib.sha256).hexdigest()


def mask_email(email: str) -> str:
    local, separator, domain = email.partition("@")
    if not separator or not local:
        return "[email]"
    return f"{local[0]}•••@{domain}"


def mask_ip(ip: str) -> str:
    address = ipaddress.ip_address(ip)
    if address.version == 4:
        return ".".join(str(address).split(".")[:2]) + ".•.•"
    return ":".join(f"{int(part, 16):x}" for part in address.exploded.split(":")[:4]) + ":•:•:•:•"


def redact(text: str) -> str:
    text = re.sub(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", "[pan]", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(Bearer\s+|(?:access_token|refresh_token|token)\s*=\s*)[^\s&\"'<>]+",
                  r"\1[token]", text, flags=re.IGNORECASE)
    text = re.sub(r'("(?:access_token|refresh_token|token)"\s*:\s*")(?:\\.|[^"\\])*"',
                  r'\1[token]"', text, flags=re.IGNORECASE)
    text = re.sub(r"[A-Za-z0-9+/=_-]{32,}", "[token]", text)
    return re.sub(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
                  lambda match: mask_email(match.group()), text)
