"""Offline checks for the supported subset of InlineKeyboardMarkup."""
from telegram_html import check_id, web


_ACTIONS = {"url", "callback_data", "copy_text", "web_app"}
_FIELDS = _ACTIONS | {"text", "style", "icon_custom_emoji_id"}


def _field(obj, name):
    if not isinstance(obj, dict) or obj.keys() != {name}:
        raise ValueError(f"expected an object containing only {name}")
    return obj[name]


def _button(button):
    if not isinstance(button, dict) or not button.keys() <= _FIELDS:
        raise ValueError("expected a button with supported fields only")
    label = button.get("text")
    if not isinstance(label, str) or not label.strip():
        raise ValueError("button text must be a nonblank string")
    if "style" in button and button["style"] not in ("primary", "success", "danger"):
        raise ValueError("unsupported button style")
    if "icon_custom_emoji_id" in button:
        check_id(button["icon_custom_emoji_id"])

    actions = button.keys() & _ACTIONS
    if len(actions) != 1:
        raise ValueError("expected exactly one button action")
    action, = actions
    value = button[action]
    if action == "callback_data":
        if not isinstance(value, str) or not 1 <= len(value.encode("utf-8")) <= 64:
            raise ValueError("callback_data must be 1–64 UTF-8 bytes")
    elif action == "copy_text":
        text = _field(value, "text")
        if not isinstance(text, str) or not 1 <= len(text) <= 256:
            raise ValueError("copy_text.text must be 1–256 characters")
    else:
        url = _field(value, "url") if action == "web_app" else value
        if not isinstance(url, str):
            raise ValueError("expected a URL string")
        web(url)
        if action == "web_app" and not url.lower().startswith("https://"):
            raise ValueError("web_app requires HTTPS")
    return button.get("icon_custom_emoji_id")


def validate_keyboard(markup):
    """Validate inline buttons and return all expected icon IDs in row order."""
    rows = _field(markup, "inline_keyboard")
    if not isinstance(rows, list) or not rows:
        raise ValueError("inline_keyboard must be a nonempty array")
    icons = []
    for i, row in enumerate(rows):
        if not isinstance(row, list) or not row:
            raise ValueError(f"inline_keyboard[{i}] must be a nonempty array")
        for j, button in enumerate(row):
            try:
                icon = _button(button)
            except ValueError as exc:
                raise ValueError(f"inline_keyboard[{i}][{j}] {exc}") from exc
            if icon is not None:
                icons.append(icon)
    return icons
