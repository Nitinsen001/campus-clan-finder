"""Settings edited from the admin page."""

import json
from pathlib import Path
from urllib.parse import urlsplit


SETTINGS_FILE = Path(__file__).resolve().parent / "data" / "site_config.json"
DEFAULT_VOTE_URL = "https://haveapick.com/"


def validate_vote_url(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("Enter a complete http:// or https:// link.")
    url = value.strip()
    try:
        parts = urlsplit(url)
        parts.port
    except ValueError as error:
        raise ValueError("Enter a complete http:// or https:// link.") from error
    if any(char.isspace() for char in url) or parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password:
        raise ValueError("Enter a complete http:// or https:// link.")
    return url


def load_vote_url(path: Path = SETTINGS_FILE) -> str:
    try:
        return validate_vote_url(json.loads(path.read_text(encoding="utf-8"))["vote_url"])
    except (OSError, ValueError, KeyError, TypeError):
        return DEFAULT_VOTE_URL


def save_vote_url(value: str, path: Path = SETTINGS_FILE) -> None:
    url = validate_vote_url(value)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"vote_url": url}, indent=2) + "\n", encoding="utf-8")
