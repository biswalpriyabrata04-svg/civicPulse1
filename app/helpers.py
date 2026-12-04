import os
import uuid
from datetime import datetime, timezone

from flask import current_app

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def _looks_like_image(head, extension):
    signatures = {
        ".png": head.startswith(b"\x89PNG\r\n\x1a\n"),
        ".jpg": head.startswith(b"\xff\xd8\xff"),
        ".jpeg": head.startswith(b"\xff\xd8\xff"),
        ".gif": head.startswith((b"GIF87a", b"GIF89a")),
        ".webp": head[:4] == b"RIFF" and head[8:12] == b"WEBP",
    }
    return signatures.get(extension, False)


def save_upload(file_storage):
    """Validate and persist an uploaded photo. Returns (relative_path, error)."""
    if not file_storage or not file_storage.filename:
        return None, None

    extension = os.path.splitext(file_storage.filename)[1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        return None, "Upload a PNG, JPG, WEBP or GIF image."

    head = file_storage.stream.read(16)
    file_storage.stream.seek(0)
    if not _looks_like_image(head, extension):
        return None, "That file doesn't look like a valid image."

    filename = f"{uuid.uuid4().hex}{extension}"
    destination = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    file_storage.save(destination)
    return f"uploads/{filename}", None


def _parse(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").replace(
            tzinfo=timezone.utc
        )
    except (TypeError, ValueError):
        return None


def timeago(value):
    moment = _parse(value)
    if moment is None:
        return value or ""
    seconds = int((datetime.now(timezone.utc) - moment).total_seconds())
    if seconds < 45:
        return "just now"
    if seconds < 3600:
        return f"{seconds // 60}m ago"
    if seconds < 86400:
        return f"{seconds // 3600}h ago"
    if seconds < 604800:
        return f"{seconds // 86400}d ago"
    if seconds < 2592000:
        return f"{seconds // 604800}w ago"
    return moment.strftime("%d %b %Y")


def nicedate(value):
    moment = _parse(value)
    if moment is None:
        return value or ""
    return moment.strftime("%d %b %Y, %I:%M %p UTC").replace(" 0", " ")


def initials(name):
    parts = [part for part in (name or "").split() if part]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()
