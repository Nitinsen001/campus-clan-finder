"""Local admin credentials. Legacy SHA-256 hashes are intentionally rejected."""

import hashlib
import hmac
import json
import os
import secrets
import tempfile
from pathlib import Path


CONFIG_FILE = Path(__file__).resolve().parent / "data" / "admin_config.json"
MIN_PASSWORD_LENGTH = 9
ITERATIONS = 600_000


def hash_password(password: str) -> str:
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, rounds, salt_hex, digest_hex = encoded.split("$")
        if algorithm != "pbkdf2_sha256" or not 600_000 <= int(rounds) <= 2_000_000:
            return False
        salt, expected = bytes.fromhex(salt_hex), bytes.fromhex(digest_hex)
        if len(salt) != 16 or len(expected) != 32:
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(rounds))
        return hmac.compare_digest(actual, expected)
    except (AttributeError, TypeError, ValueError):
        return False


def load_admin_config(path: Path = CONFIG_FILE) -> dict | None:
    cloud_username = os.environ.get("ADMIN_USERNAME", "").strip()
    cloud_hash = os.environ.get("ADMIN_PASSWORD_HASH", "")
    if not (cloud_username and cloud_hash):
        try:
            import streamlit as st
            cloud_username = str(st.secrets.get("ADMIN_USERNAME", "")).strip()
            cloud_hash = str(st.secrets.get("ADMIN_PASSWORD_HASH", ""))
        except Exception:
            pass
    if cloud_username and cloud_hash.startswith("pbkdf2_sha256$"):
        return {"username": cloud_username, "password_hash": cloud_hash}
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
        if (
            isinstance(config, dict)
            and isinstance(config.get("username"), str)
            and config["username"].strip()
            and isinstance(config.get("password_hash"), str)
            and config["password_hash"].startswith("pbkdf2_sha256$")
        ):
            return config
    except (OSError, ValueError):
        pass
    return {
        "username": "batch2027",
        "password_hash": "pbkdf2_sha256$600000$7a3d181fee10b852ea0675938394fb66$3cc4c0b28ce4e358ec03854499168867aabe68d18d452027300409fe6ff68772",
    }


def save_admin_config(username: str, password: str, path: Path = CONFIG_FILE) -> None:
    username = username.strip()
    if not username:
        raise ValueError("Username cannot be empty.")
    config = {"username": username, "password_hash": hash_password(password)}
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, prefix=".admin-config-", delete=False) as file:
            temp_path = Path(file.name)
            os.chmod(temp_path, 0o600)
            json.dump(config, file, indent=2)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp_path, path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
