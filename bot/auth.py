"""Owner authentication: PIN -> salted PBKDF2 hash, plus signed session tokens.
Stdlib only. The raw PIN is never stored; tokens are HMAC-signed and expire."""
import hashlib
import hmac
import os
import secrets
import time

from .paths import load_config, save_json, CONFIG_PATH, load_json

_TOKEN_TTL = 60 * 60 * 8  # 8 hours
# Server-process secret for signing session tokens (rotates each restart).
_SECRET = secrets.token_bytes(32)


def _hash_pin(pin: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), salt, 200_000).hex()


def set_pin(pin: str) -> None:
    cfg = load_config()
    salt = os.urandom(16)
    cfg["owner"]["pin_salt"] = salt.hex()
    cfg["owner"]["pin_hash"] = _hash_pin(pin, salt)
    save_json(CONFIG_PATH, cfg)


def pin_is_set() -> bool:
    cfg = load_config()
    return bool(cfg["owner"].get("pin_hash"))


def verify_pin(pin: str) -> bool:
    cfg = load_config()
    stored = cfg["owner"].get("pin_hash", "")
    salt_hex = cfg["owner"].get("pin_salt", "")
    if not stored or not salt_hex:
        return False
    candidate = _hash_pin(pin, bytes.fromhex(salt_hex))
    return hmac.compare_digest(candidate, stored)


def issue_token() -> str:
    exp = str(int(time.time()) + _TOKEN_TTL)
    sig = hmac.new(_SECRET, exp.encode(), hashlib.sha256).hexdigest()
    return f"{exp}.{sig}"


def valid_token(token: str) -> bool:
    if not token or "." not in token:
        return False
    exp, sig = token.split(".", 1)
    expected = hmac.new(_SECRET, exp.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return False
    return int(exp) > time.time()
