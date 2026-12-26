"""Print validated Telegram requests as JSON. Offline only, including with --split."""
import argparse
import json
import re
import sys

from telegram_html import (BLOCK, LIMITS, MEDIA, TAG, VOID, LimitExceeded,
                           build, check, parse, read_input, require)


def sections(source, rich):
    """Find boundaries in already validated source, keeping original HTML and entities."""
    depth = start = 0
    blocks = BLOCK | MEDIA.keys() | {"tg-map"}
    tokens = re.compile(TAG.pattern + r"|</[a-z][a-z0-9-]*>|\s+")
    for match in tokens.finditer(source):
        if match[0].isspace():
            if depth or match.end() == len(source):
                continue
            end = match.end()
        elif match[1] is None:
            depth -= 1
            continue
        else:
            boundary = rich and not depth and match[1] in blocks and match[1] != "hr"
            depth += match[1] not in VOID and not match[3]
            if not boundary:
                continue
            end = match.start()
        if source[start:end].strip():
            yield source[start:end]
            start = end
    yield source[start:]


def split_html(source, mode, media=(), limit=None):
    """Return (HTML, bindings) pairs. Never split the inside of a formatted element."""
    require(mode in ("classic", "rich"), "split only classic or rich sends")
    maximum = LIMITS[mode]
    limit = maximum if limit is None else limit
    require(type(limit) is int and 1 <= limit <= maximum, f"limit must be 1–{maximum}")
    try:
        report = check(source, mode, media)
        if report["characters"] <= limit:
            return [(source, media)]
    except LimitExceeded:
        pass  # All syntax and binding checks precede the aggregate limits.

    def bindings(html):
        if not media:
            return []
        used = {node.get("src", "").partition("?id=")[2]
                for node in parse(html, True).iter() if node.tag in MEDIA
                and node.get("src", "").startswith("tg://")}
        return [b for b in media if b["id"] in used]

    chunks = []
    group = []
    counts = [0, 0, 0]
    for index, part in enumerate(sections(source, mode == "rich"), 1):
        try:
            stats = check(part, mode, bindings(part))
        except ValueError as exc:
            raise ValueError(f"section {index} must stand alone for splitting ({exc})") from exc
        costs = [stats["characters"], stats["blocks_estimate"], stats["media"]]
        require(costs[0] <= limit, f"section {index} exceeds {limit} characters. Shorten it or attach a document")
        totals = [a + b for a, b in zip(counts, costs)]
        if any(n > cap for n, cap in zip(totals, (limit, 500, 50))):
            html = "".join(group)
            chunks.append((html, bindings(html)))
            group, totals = [], costs
        group.append(part)
        counts = totals
    html = "".join(group)
    chunks.append((html, bindings(html)))
    return chunks


def plans(mode, chat_id, source, media=(), *, split=False, limit=None, reply_markup=None, **options):
    """Validate all parts before returning any. Keep a keyboard on the final part only."""
    require(split or limit is None, "--limit requires --split")
    if split:
        require(options.get("message_id") is None, "cannot turn one edit into multiple messages")
        parts = split_html(source, mode, media, limit)
    else:
        parts = [(source, media)]
    return [build(mode, chat_id, html, bindings,
                  reply_markup=reply_markup if i == len(parts) - 1 else None, **options)
            for i, (html, bindings) in enumerate(parts)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=LIMITS)
    parser.add_argument("file", nargs="?", default="-", help="UTF-8 HTML, default stdin")
    parser.add_argument("--chat-id", required=True, help="integer or @username")
    parser.add_argument("--media", help="JSON array of Rich media bindings")
    parser.add_argument("--keyboard", help="JSON InlineKeyboardMarkup object")
    parser.add_argument("--photo", help="caption send only, file_id, HTTP(S) or attach://name")
    parser.add_argument("--edit", type=int, metavar="MESSAGE_ID")
    parser.add_argument("--draft-id", type=int)
    parser.add_argument("--ltr", action="store_true", help="Rich and draft default to RTL")
    parser.add_argument("--skip-entity-detection", action="store_true")
    parser.add_argument("--split", action="store_true", help="split classic or rich sends")
    parser.add_argument("--limit", type=int, help="smaller character budget with --split")
    args = parser.parse_args()
    try:
        chat = args.chat_id
        if re.fullmatch(r"-?[0-9]+", chat):
            chat = int(chat)
            require(chat, "chat ID cannot be zero")
        else:
            require(re.fullmatch(r"@[a-zA-Z0-9_]+", chat), "use a numeric chat ID or @username")
        keyboard = json.loads(read_input(args.keyboard)) if args.keyboard else None
        require(not args.keyboard or isinstance(keyboard, dict), "expected an inline keyboard object")
        media = json.loads(read_input(args.media)) if args.media else []
        result = plans(args.mode, chat, read_input(args.file), media,
                       reply_markup=keyboard, split=args.split, limit=args.limit,
                       is_rtl=not args.ltr, skip_entity_detection=args.skip_entity_detection,
                       message_id=args.edit, draft_id=args.draft_id, photo=args.photo)
        output = [dict(method=m, payload=p, report=r) for m, p, r in result]
        sys.stdout.buffer.write((json.dumps(output, ensure_ascii=False, indent=2) + "\n").encode())
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
