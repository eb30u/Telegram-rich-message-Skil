"""Shared validation for Rich HTML, Markdown and explicit block media."""
import re
from urllib.parse import urlsplit

PROPERTIES = {
    "photo": {"has_spoiler"},
    "video": {"thumbnail", "cover", "start_timestamp", "width", "height", "duration",
              "supports_streaming", "has_spoiler"},
    "animation": {"thumbnail", "width", "height", "duration", "has_spoiler"},
    "audio": {"thumbnail", "duration", "performer", "title"},
    "voice_note": {"duration"},
    "document": {"thumbnail", "disable_content_type_detection"},
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def web(url):
    require(isinstance(url, str), "expected URL string")
    parsed = urlsplit(url)
    require(parsed.scheme in ("http", "https") and parsed.hostname and parsed.username is None
            and not re.search(r"[\s\\\x00-\x1F\x7F]", url),
            "expected absolute HTTP(S) URL without credentials")
    _ = parsed.port
    return url


def file_reference(ref, *, reuse_only=False):
    """Return a multipart name, never a path. Network and uploads belong to the sender."""
    require(isinstance(ref, str) and ref, "missing file reference")
    if reuse_only:
        require("://" not in ref, "this operation requires an existing Telegram file_id")
    if ref.startswith("attach://"):
        require(re.fullmatch("attach://[A-Za-z0-9_-]+", ref), "bad multipart name")
        return ref[9:]
    if "://" in ref:
        web(ref)
    else:
        require(re.fullmatch("[A-Za-z0-9_-]+", ref), "expected file_id, HTTP(S), or attach://part")


def media_parts(item, *, reuse_only=False):
    """Validate one nested InputMedia and collect every referenced upload."""
    require(isinstance(item, dict), "expected an InputMedia object")
    kind = item.get("type")
    require(isinstance(kind, str) and kind in PROPERTIES, "unsupported Rich media type")
    require(not (item.keys() & {"caption", "parse_mode", "caption_entities", "show_caption_above_media"}),
            "put captions in figcaption or RichBlockCaption, not inside InputMedia")
    require(item.keys() <= PROPERTIES[kind] | {"type", "media"}, f"unsupported property on {kind}")
    parts = set()
    for key in ("media", "thumbnail", "cover"):
        if key != "media" and key not in item:
            continue
        part = file_reference(item.get(key), reuse_only=reuse_only)
        if key == "thumbnail":
            require(part and item["media"].startswith("attach://"),
                    "thumbnail must be a new JPEG part with a multipart upload")
        if part:
            require(part not in parts, "use distinct parts for media, thumbnail and cover")
            parts.add(part)
    for key in item.keys() - {"type", "media", "cover", "thumbnail"}:
        value = item[key]
        if key in {"width", "height", "duration", "start_timestamp"}:
            require(type(value) is int and value >= 0, f"{key} must be a nonnegative integer")
        elif key in {"performer", "title"}:
            require(isinstance(value, str), f"{key} must be text")
        else:
            require(type(value) is bool, f"{key} must be boolean")
    return parts
