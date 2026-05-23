import os
import secrets
from pathlib import Path
from app.core.config import get_settings

settings = get_settings()


def sanitize_filename(filename: str) -> str:
    """Sanitize uploaded filename to prevent directory traversal."""
    # Remove any path components
    filename = Path(filename).name
    # Remove special characters except dots and dashes
    filename = "".join(c for c in filename if c.isalnum() or c in "._-")
    # Limit length
    name, ext = os.path.splitext(filename)
    if len(name) > 200:
        name = name[:200]
    return f"{name[:200]}{ext}"


def validate_upload_file(filename: str, file_size: int) -> tuple[bool, str]:
    """Validate uploaded file."""
    # Check extension
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in settings.ALLOWED_EXTENSIONS:
        return False, f"File type .{ext} not allowed. Allowed: {', '.join(settings.ALLOWED_EXTENSIONS)}"

    # Check size
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if file_size > max_bytes:
        return False, f"File size exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit"

    return True, "OK"


def generate_secure_id() -> str:
    """Generate secure random ID."""
    return secrets.token_urlsafe(32)
