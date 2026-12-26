"""Assemble one game localization notice offline, with named upload parts."""

import argparse
import json
from html import escape

from rich_message import check_rich, load_json
from telegram_html import require


def group(items, layout):
    require(layout in ("slideshow", "collage"), "choose slideshow or collage")
    require(isinstance(items, list), "shots must be a list")
    media = []
    elements = []
    for i, item in enumerate(items, 1):
        require(isinstance(item, dict), "expected a shot object")
        kind = item.get("kind", "photo")
        require(kind in ("photo", "video"), "expected photo/video")
        key = f"shot_{i}"
        value = item.get("file_id", "attach://" + key)
        require(
            isinstance(value, str) and (not item.get("file_id") or "://" not in value),
            "provide a Telegram file_id, or omit for upload",
        )
        media.append({"id": key, "media": {"type": kind, "media": value}})
        url = f"tg://{kind}?id={key}"
        elements.append(
            f'<img src="{url}"/>' if kind == "photo" else f'<video src="{url}"></video>'
        )
    if not elements:
        return "", []
    tag = "figure" if len(elements) == 1 else "tg-" + layout
    return f"<{tag}>" + "".join(elements) + f"</{tag}>", media


def build(data):
    require(isinstance(data, dict), "expected one game")

    def text(key):
        val = data.get(key, "")
        require(isinstance(val, str), f"expected text in {key}")
        return escape(val.strip(), quote=False)

    title, platform, team = text("title"), text("platform"), text("team")
    require(title and platform and team, "title, platform and team are required")
    free = data.get("free")
    require(free is None or type(free) is bool, "free must be a boolean")
    price = text("price")
    require(not (free and price), "conflicting free and paid notices")
    verb = text("announcement") or "منتشر شد."
    line = f"توسط {team} برای {platform}" + (" به‌صورت رایگان" if free else "")
    parts = [f"<h2>فارسی‌ساز بازی {title}</h2>", f"<p>{line} {verb}</p>"]
    html, media = group(data.get("shots", []), data.get("layout", "slideshow"))
    if html:
        parts.append(html)
    if text("intro"):
        parts.append(f"<p>{text('intro')}</p>")
    if text("notice"):
        parts.append(f"<blockquote><p>{text('notice')}</p></blockquote>")
    if price:
        parts.append(f"<p><b>{price}</b></p>")
    for action in data.get("actions", []):
        require(
            isinstance(action, dict)
            and isinstance(action.get("label"), str)
            and isinstance(action.get("url"), str)
            and action["url"].startswith("https://"),
            "each action needs a label and HTTPS URL",
        )
        parts.append(
            '<tg-button-row align="center"><tg-button type="url" style="primary" url="'
            + escape(action["url"])
            + '">'
            + escape(action["label"])
            + "</tg-button></tg-button-row>"
        )
    if text("footer"):
        parts.append(f"<footer>{text('footer')}</footer>")
    result = {"is_rtl": True, "html": "".join(parts)}
    if media:
        result["media"] = media
    check_rich(result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="one UTF-8 JSON notice, or - for stdin")
    args = parser.parse_args()
    try:
        print(json.dumps(build(load_json(args.file)), ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError) as error:
        parser.error(str(error))
