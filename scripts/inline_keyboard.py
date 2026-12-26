"""Button action validation shared by inline keyboards and Rich messages."""
import re
from rich_parts import require, web

CHATS = {"allow_user_chats", "allow_bot_chats", "allow_group_chats", "allow_channel_chats"}
QUERY = {"switch_inline_query", "switch_inline_query_current_chat"}
CHOSEN = "switch_inline_query_chosen_chat"
ACTIONS = QUERY | {CHOSEN, "url", "callback_data", "copy_text", "web_app", "login_url", "disabled"}
HTML_FLAGS = {name.replace("_", "-") for name in CHATS} | {"request-write-access"}


def _object(value, fields, optional=()):
    require(isinstance(value, dict) and set(fields) <= value.keys() <= set(fields) | set(optional),
            f"expected fields {sorted(fields)} with optional {sorted(optional)}")


def validate_action(button, *, rich=False):
    """The caller checks the label, which is plain for keyboards and RichText for Rich."""
    require(isinstance(button, dict), "expected button object")
    actions = button.keys() & ACTIONS
    require(len(actions) == 1, "expected exactly one supported button action")
    action, = actions
    options = {"style"} if rich else {"style", "icon_custom_emoji_id"}
    _object(button, {"text", action}, options)
    styles = {"primary", "danger", "success"}
    if rich and action == "callback_data":
        styles.add("link")
    if "style" in button:
        require(isinstance(button["style"], str) and button["style"] in styles, "unsupported button style")
    value = button[action]
    if action == "callback_data":
        require(isinstance(value, str) and 1 <= len(value.encode()) <= 64, "callback_data must be 1–64 bytes")
    elif action == "copy_text":
        _object(value, {"text"})
        require(isinstance(value["text"], str) and 1 <= len(value["text"]) <= 256,
                "copy text must be 1–256 characters")
    elif action == "url":
        if not (isinstance(value, str) and re.fullmatch(r"tg://user\?id=[1-9][0-9]*", value)):
            web(value)
    elif action in ("web_app", "login_url"):
        _object(value, {"url"}, {"forward_text", "request_write_access", "bot_username"}
                if action == "login_url" else set())
        require(web(value["url"]).lower().startswith("https://"), f"{action} requires HTTPS")
        for name in ("forward_text", "bot_username"):
            require(isinstance(value.get(name, ""), str), f"{name} must be a string")
        require(type(value.get("request_write_access", False)) is bool, "expected request_write_access boolean")
    elif action in QUERY:
        require(isinstance(value, str), "query must be a string")
    elif action == CHOSEN:
        _object(value, set(), CHATS | {"query"})
        require(isinstance(value.get("query", ""), str), "query must be a string")
        require(all(type(value[k]) is bool for k in value.keys() & CHATS), "expected chat flags")
    else:
        _object(value, set())
    return action


def html_action(attrs):
    """Translate documented tg-button attributes for the shared JSON checks."""
    kind = attrs.get("type")
    require(kind in ACTIONS, "unknown tg-button type")
    fields = {k.replace("-", "_"): True if k in HTML_FLAGS else v
              for k, v in attrs.items() if k not in ("style", "type")}
    if kind in QUERY | {"callback_data", "url"}:
        key = "query" if kind in QUERY else ("data" if kind == "callback_data" else "url")
        _object(fields, {key})
        value = fields[key]
    else:
        value = fields
    button = {"text": "", kind: value}
    if "style" in attrs:
        button["style"] = attrs["style"]
    return validate_action(button, rich=True)


def validate_keyboard(markup):
    """Return expected icon IDs in row order, including duplicate uses."""
    from telegram_html import check_id
    _object(markup, {"inline_keyboard"})
    rows = markup["inline_keyboard"]
    require(isinstance(rows, list) and rows, "inline_keyboard must be a nonempty array")
    icons = []
    for i, row in enumerate(rows):
        require(isinstance(row, list) and row, f"inline_keyboard[{i}] must be a nonempty array")
        for j, button in enumerate(row):
            try:
                validate_action(button)
                require(isinstance(button["text"], str) and button["text"].strip(),
                        "expected nonblank button label")
                if "icon_custom_emoji_id" in button:
                    check_id(button["icon_custom_emoji_id"])
                    icons.append(button["icon_custom_emoji_id"])
            except ValueError as exc:
                raise ValueError(f"inline_keyboard[{i}][{j}] {exc}") from exc
    return icons


def validate_reply_markup(markup, *, inline_only=False):
    """Validate the outer reply controls. Leave user/chat filter details to the SDK."""
    from telegram_html import check_id
    require(isinstance(markup, dict), "expected reply_markup object")
    if inline_only or "inline_keyboard" in markup:
        return validate_keyboard(markup)
    optional = {"selective", "input_field_placeholder"}
    require(type(markup.get("selective", False)) is bool, "selective must be boolean")
    hint = markup.get("input_field_placeholder", " ")
    require(isinstance(hint, str) and 1 <= len(hint) <= 64, "invalid input placeholder")
    for flag in ("remove_keyboard", "force_reply"):
        if flag in markup:
            _object(markup, {flag}, optional if flag == "force_reply" else {"selective"})
            require(markup[flag] is True, f"{flag} must be true")
            return []
    flags = {"is_persistent", "resize_keyboard", "one_time_keyboard"}
    _object(markup, {"keyboard"}, flags | optional)
    require(all(type(markup[k]) is bool for k in flags & markup.keys()), "invalid keyboard flags")
    rows = markup["keyboard"]
    require(isinstance(rows, list) and rows, "missing keyboard rows")
    actions = {"request_users", "request_chat", "request_managed_bot", "request_contact",
               "request_location", "request_poll", "web_app"}
    icons = []
    for row in rows:
        require(isinstance(row, list) and row, "empty reply keyboard row")
        for item in row:
            button = {"text": item} if isinstance(item, str) else item
            _object(button, {"text"}, actions | {"icon_custom_emoji_id", "style"})
            require(isinstance(button["text"], str) and button["text"].strip(), "empty reply label")
            require(button.get("style", "primary") in ("primary", "danger", "success"), "invalid style")
            if "icon_custom_emoji_id" in button:
                check_id(button["icon_custom_emoji_id"])
                icons.append(button["icon_custom_emoji_id"])
            chosen = actions & button.keys()
            require(len(chosen) <= 1, "conflicting reply button actions")
            for action in chosen:
                if action == "web_app":
                    validate_action(button)
                elif action in ("request_contact", "request_location"):
                    require(type(button[action]) is bool, f"expected Boolean for {action}")
                else:
                    require(isinstance(button[action], dict), f"expected object for {action}")
    return icons
