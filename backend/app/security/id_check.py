import hashlib
import hmac
import re


def normalize_last4(value: str) -> str:
    digits = re.sub(r"\D", "", value or "")
    if len(digits) != 4:
        raise ValueError("Enter exactly four digits")
    return digits


def fingerprint_last4(value: str, secret: str) -> str:
    normalized = normalize_last4(value)
    return hmac.new(secret.encode(), normalized.encode("ascii"), hashlib.sha256).hexdigest()


def matches(value: str, stored: str, secret: str) -> bool:
    try:
        candidate = fingerprint_last4(value, secret)
    except ValueError:
        return False
    return bool(stored) and hmac.compare_digest(candidate, stored)
