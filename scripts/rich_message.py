"""Plan one Bot API Rich request from InputRichMessage JSON. No token or network."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import sys

from inline_keyboard import validate_reply_markup
from rich_blocks import check_blocks, fields, integer, string
from rich_parts import require
from telegram_html import check, read_input

SOURCES = {"html", "markdown", "blocks"}
TEMPLATES = Path(__file__).resolve().parents[1] / "assets" / "templates"
SAMPLE_DIR = TEMPLATES.parent / "sample"
SAMPLE_FILES = {
    "weekly": {"chart": SAMPLE_DIR / "pages.png", "data": SAMPLE_DIR / "pages.csv"},
    "motion": {"night_mode_demo": SAMPLE_DIR / "night.mp4"},
    "collage": {
        "yard": SAMPLE_DIR / "yard.jpg",
        "ceiling": SAMPLE_DIR / "ceiling.jpg",
        "rosette": SAMPLE_DIR / "rosette.mp4",
    },
    "slideshow": {
        "passage": SAMPLE_DIR / "passage.jpg",
        "nuts": SAMPLE_DIR / "nuts.jpg",
        "carpets": SAMPLE_DIR / "carpets.jpg",
        "weave": SAMPLE_DIR / "weave.mp4",
    },
}
SEND = "sendRichMessage"
DRAFT = "sendRichMessageDraft"
EDIT = "editMessageText"
EPHEMERAL = "editEphemeralMessageText"
INLINE = "InputRichMessageContent"
OPTIONS = {
    SEND: ("chat_id? business_connection_id? message_thread_id? direct_messages_topic_id? "
           "ephemeral_message_parameters? disable_notification? protect_content? "
           "allow_paid_broadcast? message_effect_id? suggested_post_parameters? "
           "reply_parameters? reply_markup?"),
    DRAFT: "chat_id draft_id message_thread_id? can_stop? keep_on_stop?",
    EDIT: "chat_id? message_id? inline_message_id? business_connection_id? reply_markup?",
    EPHEMERAL: "chat_id receiver_user_id ephemeral_message_id reply_markup?",
    INLINE: "",
}


def check_rich(message, *, draft=False, reuse_only=False):
    fields(message, "html? markdown? blocks? media? is_rtl? skip_entity_detection?")
    keys = message.keys() & SOURCES
    require(len(keys) == 1, "choose exactly one of html, markdown or blocks")
    source, = keys
    for name in ("is_rtl", "skip_entity_detection"):
        require(type(message.get(name, False)) is bool, f"{name} must be boolean")
    if source == "blocks":
        require("media" not in message, "put media inside each native block")
        report = check_blocks(message[source], draft=draft, reuse_only=reuse_only)
    else:
        media = message.get("media", [])
        require(isinstance(media, list), "media must be an array")
        require(isinstance(message[source], str), "expected a string source")
        if source == "markdown":
            from rich_markdown import check_markdown
            report = check_markdown(message[source], media, draft=draft, reuse_only=reuse_only)
        else:
            report = check(message[source], "draft" if draft else "rich", media, reuse_only=reuse_only)
    report["source"] = source
    return report


def _routing(method, options):
    require(method in OPTIONS, "unsupported Rich operation")
    fields(options, OPTIONS[method])
    if "chat_id" in options:
        chat = options["chat_id"]
        require((type(chat) is int and chat != 0) or
                (isinstance(chat, str) and re.fullmatch(r"@[a-zA-Z0-9_]+", chat)), "invalid chat_id")
    for k in options.keys() & {"message_id", "message_thread_id", "direct_messages_topic_id",
                               "receiver_user_id", "ephemeral_message_id"}:
        integer(options[k], 1)
    for k in options.keys() & {"inline_message_id", "business_connection_id", "message_effect_id"}:
        string(options[k])
    for k in options.keys() & {"disable_notification", "protect_content", "allow_paid_broadcast",
                               "can_stop", "keep_on_stop"}:
        require(type(options[k]) is bool, f"{k} must be boolean")
    if method == EDIT:
        if "inline_message_id" in options:
            require(not options.keys() & {"chat_id", "message_id"}, "choose one edit target")
        else:
            require({"chat_id", "message_id"} <= options.keys(), "edits need chat_id and message_id")
    elif method == DRAFT:
        integer(options["chat_id"], 1)
        integer(options["draft_id"])
        require(options["draft_id"] != 0, "draft_id must be nonzero")
        require(not options.get("keep_on_stop") or options.get("can_stop"), "enable can_stop first")
    elif method == SEND:
        ephemeral = options.get("ephemeral_message_parameters", {})
        fields(ephemeral, "receiver_user_id? callback_query_id? replace_callback_query_message?")
        if "ephemeral_message_parameters" in options:
            require({"receiver_user_id", "callback_query_id"} & ephemeral.keys(), "missing ephemeral target")
            if "receiver_user_id" in ephemeral:
                integer(ephemeral["receiver_user_id"], 1)
            if "callback_query_id" in ephemeral:
                string(ephemeral["callback_query_id"])
            replace = ephemeral.get("replace_callback_query_message", False)
            require(type(replace) is bool and (not replace or "callback_query_id" in ephemeral),
                    "replacement needs a callback")
        require("chat_id" in options or ("callback_query_id" in ephemeral and
                "receiver_user_id" not in ephemeral), "missing chat_id")
        for k in options.keys() & {"reply_parameters", "suggested_post_parameters"}:
            require(isinstance(options[k], dict), f"expected {k} object")
        if "reply_parameters" in options:
            integer(options["reply_parameters"].get("message_id"), 1)


def request(message, method=SEND, **options):
    """Return a method, payload and report. INLINE is a content type, never an endpoint."""
    _routing(method, options)
    report = check_rich(message, draft=method == DRAFT,
                        reuse_only=method == INLINE or "inline_message_id" in options)
    if "reply_markup" in options:
        inline_only = method != SEND or "business_connection_id" in options
        report["custom_emoji_ids"].extend(validate_reply_markup(options["reply_markup"], inline_only=inline_only))
    payload = deepcopy(dict(options, rich_message=message))
    require(not set(report["multipart"]).intersection(payload), "upload part conflicts with parameter")
    if options.get("allow_paid_broadcast"):
        report.setdefault("warnings", []).append("Paid broadcast enabled. Requires explicit spending approval.")
    return method, payload, report


def load_json(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            require(key not in obj, f"duplicate JSON key {key}")
            obj[key] = value
        return obj
    return json.loads(read_input(path), object_pairs_hook=unique)


def verify_uploads(report, files):
    """Check an explicit user-selected mapping. Content never supplies a path."""
    expected = set(report["multipart"])
    require(set(files) == expected, f"expected exactly these multipart names {sorted(expected)}")
    sizes = {}
    for name, value in files.items():
        path = Path(value)
        require(path.is_file() and re.fullmatch(r"\.[a-zA-Z0-9]{1,8}", path.suffix),
                f"{name} requires a file with an extension")
        sizes[name] = path.stat().st_size
        require(sizes[name] > 0, f"{name} is empty")
    return sizes


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", nargs="?", help="UTF-8 InputRichMessage JSON file or - for stdin")
    p.add_argument("--list", action="store_true", help="list bundled templates")
    p.add_argument("--template", choices=sorted(f.stem for f in TEMPLATES.glob("*.json")))
    p.add_argument("--chat-id")
    p.add_argument("--options", help="method parameters JSON, excluding rich_message")
    p.add_argument("--keyboard", help="reply markup JSON (inline only on edits)")
    uploads = p.add_mutually_exclusive_group()
    uploads.add_argument("--part", action="append", default=[], metavar="NAME=PATH",
                         help="verify an explicit local upload, repeat for each part")
    uploads.add_argument("--sample-files", action="store_true",
                         help="check bundled files for " + ", ".join(SAMPLE_FILES))
    group = p.add_mutually_exclusive_group()
    group.add_argument("--edit", type=int, metavar="MESSAGE_ID")
    group.add_argument("--inline-edit", metavar="INLINE_MESSAGE_ID")
    group.add_argument("--inline-result", action="store_true", help="build InputRichMessageContent")
    group.add_argument("--draft-id", type=int)
    group.add_argument("--ephemeral-edit", type=int, metavar="EPHEMERAL_MESSAGE_ID")
    args = p.parse_args()
    try:
        if args.list:
            for path in sorted(TEMPLATES.glob("*.json")):
                msg = load_json(path)
                print(path.stem, next(iter(SOURCES & msg.keys())), sep="\t")
            return
        require(bool(args.file) != bool(args.template), "provide a file or --template")
        message = load_json(args.file or TEMPLATES / (args.template + ".json"))
        opts = load_json(args.options) if args.options else {}
        require(isinstance(opts, dict), "options must be a JSON object")
        extra = {}
        if args.chat_id is not None:
            chat = args.chat_id
            extra["chat_id"] = int(chat) if re.fullmatch("-?[0-9]+", chat) else chat
        if args.keyboard:
            extra["reply_markup"] = load_json(args.keyboard)
        method = INLINE if args.inline_result else SEND
        for value, key, op in ((args.edit, "message_id", EDIT),
                               (args.inline_edit, "inline_message_id", EDIT),
                               (args.draft_id, "draft_id", DRAFT),
                               (args.ephemeral_edit, "ephemeral_message_id", EPHEMERAL)):
            if value is not None:
                extra[key] = value
                method = op
        require(not extra.keys() & opts.keys(), "conflicting CLI and JSON parameters")
        require(not (opts.keys() & {"method", "message", "rich_message"}), "provide only method options")
        method, payload, report = request(message, method, **opts, **extra)
        if args.sample_files:
            require(args.template in SAMPLE_FILES,
                    "--sample-files requires --template with one of " + ", ".join(SAMPLE_FILES))
            report["upload_bytes"] = verify_uploads(report, SAMPLE_FILES[args.template])
        if args.part:
            files = {}
            for pair in args.part:
                key, _, path = pair.partition("=")
                require(key and path and key not in files, "use one --part NAME=PATH per file")
                files[key] = path
            report["upload_bytes"] = verify_uploads(report, files)
        output = {"content_type" if method == INLINE else "method": method, "payload": payload, "report": report}
        sys.stdout.buffer.write((json.dumps(output, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode())
    except (ValueError, OSError, RecursionError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
