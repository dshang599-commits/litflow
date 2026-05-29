"""本地配置管理 — 保存/加载 API Key 和用户偏好到 ~/.litreview/config.json"""

import json
import os
import base64

from src.session_manager import KEY_REMEMBER
import stat
from pathlib import Path

CONFIG_DIR = Path.home() / ".litreview"
CONFIG_FILE = CONFIG_DIR / "config.json"
KEY_FILE = CONFIG_DIR / ".keyfile"

DEFAULT_CONFIG = {
    "text_provider": "deepseek",
    "text_api_key": "",
    "text_model": "deepseek-v4-flash",
    "img_provider": "nano_banana",
    "img_api_key": "",
    "remember": False,
}


def ensure_config_dir():
    """Create config directory if it doesn't exist, with restricted permissions."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(CONFIG_DIR, stat.S_IRWXU)  # 0o700 — owner only
    except OSError:
        pass  # Windows may not support chmod


def _get_cipher():
    """Get or create a Fernet cipher for API key encryption.

    The encryption key is stored in KEY_FILE with 0o600 permissions.
    Falls back to plain base64 if cryptography is unavailable.
    """
    try:
        from cryptography.fernet import Fernet

        if KEY_FILE.exists():
            with open(KEY_FILE, "rb") as f:
                key = f.read()
        else:
            key = Fernet.generate_key()
            with open(KEY_FILE, "wb") as f:
                f.write(key)
            try:
                os.chmod(KEY_FILE, stat.S_IRUSR | stat.S_IWUSR)  # 0o600
            except OSError:
                pass

        return Fernet(key), True
    except ImportError:
        return None, False


def _encrypt_key(plain: str) -> str:
    """Encrypt an API key for storage. Returns base64-encoded ciphertext."""
    if not plain:
        return ""
    cipher, ok = _get_cipher()
    if ok and cipher:
        return cipher.encrypt(plain.encode()).decode()
    # Fallback: base64 (not secure, but better than plaintext)
    return "b64:" + base64.b64encode(plain.encode()).decode()


def _decrypt_key(stored: str) -> str:
    """Decrypt an API key from storage."""
    if not stored:
        return ""
    if stored.startswith("b64:"):
        try:
            return base64.b64decode(stored[4:]).decode()
        except Exception:
            return ""
    cipher, ok = _get_cipher()
    if ok and cipher:
        try:
            return cipher.decrypt(stored.encode()).decode()
        except Exception:
            return ""
    return ""


def load_config() -> dict:
    """Load saved configuration, merge with defaults. Decrypts API keys."""
    ensure_config_dir()
    if not CONFIG_FILE.exists():
        return DEFAULT_CONFIG.copy()

    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        data = {}

    config = DEFAULT_CONFIG.copy()
    config.update(data)

    # Decrypt stored API keys
    if config.get("text_api_key"):
        config["text_api_key"] = _decrypt_key(config["text_api_key"])
    if config.get("img_api_key"):
        config["img_api_key"] = _decrypt_key(config["img_api_key"])

    return config


def save_config(config: dict) -> None:
    """Save configuration to disk. Encrypts API keys when remember=True."""
    ensure_config_dir()
    config = config or {}
    data = {}

    if config.get(KEY_REMEMBER, False):
        data["text_provider"] = config.get("text_provider", DEFAULT_CONFIG["text_provider"])
        data["text_api_key"] = _encrypt_key(config.get("text_api_key", ""))
        data["text_model"] = config.get("text_model", DEFAULT_CONFIG["text_model"])
        data["img_provider"] = config.get("img_provider", DEFAULT_CONFIG["img_provider"])
        data["img_api_key"] = _encrypt_key(config.get("img_api_key", ""))
        data["remember"] = True
    else:
        data["text_provider"] = config.get("text_provider", DEFAULT_CONFIG["text_provider"])
        data["text_model"] = config.get("text_model", DEFAULT_CONFIG["text_model"])
        data["img_provider"] = config.get("img_provider", DEFAULT_CONFIG["img_provider"])
        data["text_api_key"] = ""
        data["img_api_key"] = ""
        data["remember"] = False

    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    try:
        os.chmod(CONFIG_FILE, stat.S_IRUSR | stat.S_IWUSR)  # 0o600
    except OSError:
        pass


def mask_key(key: str) -> str:
    """Return masked version of an API key: sk-a1b2...c3d4"""
    if not key or len(key) < 12:
        return key
    return key[:6] + "****" + key[-4:]
