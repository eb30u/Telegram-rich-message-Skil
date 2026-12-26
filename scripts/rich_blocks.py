"""Offline checks for outgoing InputRichBlock and RichText trees (Bot API 10.5)."""
import re
from xml.etree import ElementTree as ET

from inline_keyboard import validate_action
from layout import check_table
from rich_parts import PROPERTIES, media_parts, require, web
from telegram_html import alternative, check_id

# Field names follow the Bot API verbatim. '?' marks an optional field.
BLOCKS = {
    "paragraph": "text", "heading": "text size", "pre": "text language?",
    "footer": "text", "divider": "", "mathematical_expression": "expression",
    "anchor": "name", "list": "items", "blockquote": "blocks credit?",
    "expandable_blockquote": "blocks credit?", "pullquote": "text credit?",
    "collage": "blocks caption?", "slideshow": "blocks caption?",
    "table": "cells is_bordered? is_striped? is_compact? caption?",
    "details": "summary blocks is_open?", "map": "location zoom? width? height? caption?",
    "buttons": "buttons align?", "thinking": "text",
    **{kind: f"{kind} caption?" for kind in PROPERTIES},
}
TEXT = {
    **dict.fromkeys("bold italic underline strikethrough spoiler subscript superscript marked code".split(), "text"),
    "date_time": "text unix_time date_time_format", "text_mention": "text user",
    "custom_emoji": "custom_emoji_id alternative_text",
    "mathematical_expression": "expression", "url": "text url",
    "email_address": "text email_address", "phone_number": "text phone_number",
    "bank_card_number": "text bank_card_number", "ton_address": "text address",
    "mention": "text username", "hashtag": "text hashtag", "cashtag": "text cashtag",
    "bot_command": "text bot_command", "button": "button", "anchor": "name",
    "anchor_link": "text anchor_name", "reference": "text name",
    "reference_link": "text reference_name",
}


def fields(obj, spec):
    require(isinstance(obj, dict), "expected JSON object")
    keys = spec.split()
    required = {s for s in keys if not s.endswith("?")}
    allowed = {s.rstrip("?") for s in keys}
    require(required <= obj.keys(), f"missing fields {sorted(required - obj.keys())}")
    require(obj.keys() <= allowed, f"unexpected fields {sorted(obj.keys() - allowed)}")
    for k in obj.keys() & {"is_open", "is_header", "is_bordered", "is_striped",
                          "is_compact", "has_checkbox", "is_checked"}:
        require(obj[k] is True, f"omit {k} unless true")


def typed(obj, schema):
    require(isinstance(obj, dict), "expected a typed object")
    kind = obj.get("type")
    require(isinstance(kind, str) and kind in schema, "unknown or missing type")
    fields(obj, "type " + schema[kind])
    return kind


def array(items, name):
    require(isinstance(items, list) and items, f"{name} needs a nonempty array")
    return items


def string(value):
    require(isinstance(value, str) and value.strip(), "expected nonblank string")
    return value


def integer(value, low=None, high=None):
    require(type(value) is int and (low is None or low <= value) and
            (high is None or value <= high), "invalid integer or out of range")


def map_size(block):
    location = block["location"]
    fields(location, "latitude longitude horizontal_accuracy? live_period? heading? proximity_alert_radius?")
    for key, bound in (("latitude", 90), ("longitude", 180)):
        n = location[key]
        require(type(n) in (int, float) and -bound <= n <= bound, f"invalid {key}")
    integer(block.get("zoom", 0), 0, 24)
    w, h = block.get("width", 0), block.get("height", 0)
    integer(w, 0, 10000)
    integer(h, 0, 10000)
    require(w+h <= 10000 and (not w or not h or max(w, h) <= 20 * min(w, h)), "invalid map size")


class _Tree:
    def __init__(self, draft, reuse_only):
        self.draft = draft
        self.reuse = reuse_only or draft
        self.chars = self.count = self.depth = self.media = 0
        self.parts = set()
        self.icons = []
        self.targets = set()
        self.links = set()

    def level(self, depth):
        require(depth <= 16, "nesting exceeds 16 levels")
        self.depth = max(self.depth, depth)

    def target(self, kind, name):
        key = (kind, string(name))
        require(key not in self.targets, "duplicate anchor or reference")
        self.targets.add(key)

    def button(self, button, depth):
        validate_action(button, rich=True)
        label = button["text"]
        items = label if isinstance(label, list) else [label]
        require(any(isinstance(item, dict) or isinstance(item, str) and item.strip()
                    for item in items), "empty button label")
        self.text(label, depth, label=True)

    def text(self, node, depth, label=False):
        if isinstance(node, str):
            self.chars += len(node)
            return
        if isinstance(node, list):
            for item in array(node, "RichText"):
                require(not isinstance(item, list), "flatten nested RichText arrays")
                self.text(item, depth, label)
            return
        self.level(depth)
        kind = typed(node, TEXT)
        require(not label or kind in ("date_time", "custom_emoji"), "bad Rich button label")
        if "text" in node:
            self.text(node["text"], depth+1, label)
        if kind == "date_time":
            integer(node["unix_time"])
            fmt = node["date_time_format"]
            require(isinstance(fmt, str) and re.fullmatch("r|w?[dD]?[tT]?", fmt), "invalid date_time_format")
        elif kind == "text_mention":
            user = node["user"]
            require(isinstance(user, dict) and type(user.get("is_bot")) is bool, "expected Telegram User")
            integer(user.get("id"), 1)
            string(user.get("first_name"))
        elif kind == "custom_emoji":
            check_id(node["custom_emoji_id"])
            alternative(node["alternative_text"])
            self.icons.append(node["custom_emoji_id"])
            self.chars += len(node["alternative_text"])
        elif kind == "button":
            self.button(node["button"], depth+1)
        elif kind == "mathematical_expression":
            self.chars += len(string(node["expression"]))
        elif kind == "url":
            web(node["url"])
        elif kind in ("anchor", "reference"):
            self.target(kind, node["name"])
        elif kind in ("anchor_link", "reference_link"):
            target = kind.removesuffix("_link")
            name = node[target+"_name"]
            if target != "anchor" or name != "":
                self.links.add((target, string(name)))
        else:
            for key in node.keys() - {"type", "text"}:
                string(node[key])

    def table(self, cells, depth):
        # Reuse the HTML grid algorithm for overlap and column limits.
        grid = ET.Element("table")
        for row in array(cells, "cells"):
            self.count += 1
            tr = ET.SubElement(grid, "tr")
            for cell in array(row, "row"):
                fields(cell, "text? is_header? colspan? rowspan? align valign")
                for span in ("rowspan", "colspan"):
                    integer(cell.get(span, 1), 1)
                ET.SubElement(tr, "td", {k: str(cell[k]) for k in cell.keys() &
                                          {"align", "valign", "rowspan", "colspan"}})
                if "text" in cell:
                    self.text(cell["text"], depth+1)
        check_table(grid)

    def visit(self, blocks, depth=1, gallery=False):
        self.level(depth)
        for index, block in enumerate(array(blocks, "blocks")):
            try:
                self.count += 1
                require(self.count <= 500, "more than 500 blocks, list items or rows")
                kind = typed(block, BLOCKS)
                if gallery:
                    require(kind in ("photo", "video", "animation"), "expected visual gallery media")
                self.block(kind, block, depth)
            except ValueError as exc:
                raise ValueError(f"blocks[{index}] {exc}") from exc

    def block(self, kind, block, depth):
        require(kind != "thinking" or self.draft, "thinking is draft only")
        for key in ("text", "summary", "credit"):
            if key in block:
                self.text(block[key], depth+1)
        if "caption" in block:
            caption = block["caption"]
            if kind == "table":
                self.text(caption, depth+1)
            else:
                fields(caption, "text credit?")
                for value in caption.values():
                    self.text(value, depth+1)
        if "blocks" in block:
            self.visit(block["blocks"], depth+1, kind in ("collage", "slideshow"))
        if kind in PROPERTIES:
            item = block[kind]
            require(isinstance(item, dict) and item.get("type") == kind, f"expected InputMedia for {kind}")
            self.parts.update(media_parts(item, reuse_only=self.reuse))
            self.media += 1
        elif kind == "map":
            map_size(block)
        elif kind == "heading":
            integer(block["size"], 1, 6)
        elif kind == "pre":
            require(isinstance(block.get("language", ""), str), "invalid language")
        elif kind == "anchor":
            self.target(kind, block["name"])
        elif kind == "mathematical_expression":
            self.chars += len(string(block["expression"]))
        elif kind == "table":
            self.table(block["cells"], depth)
        elif kind == "list":
            for item in array(block["items"], "items"):
                fields(item, "blocks has_checkbox? is_checked? value? type?")
                self.count += 1
                require(not item.get("is_checked") or item.get("has_checkbox"), "missing has_checkbox")
                require(item.get("type", "1") in ("1", "I", "i", "A", "a"), "invalid label type")
                integer(item.get("value", 1))
                self.visit(item["blocks"], depth+2)
        elif kind == "buttons":
            row = array(block["buttons"], "buttons")
            require(len(row) <= 8 and block.get("align", "center") in ("left", "center", "right"),
                    "invalid button count or alignment")
            for button in row:
                self.button(button, depth+1)


def check_blocks(blocks, *, draft=False, reuse_only=False):
    tree = _Tree(draft, reuse_only)
    tree.visit(blocks)
    require(tree.links <= tree.targets, "unresolved anchor or reference")
    require(tree.count <= 500 and tree.chars <= 32768 and tree.media <= 50, "Rich message exceeds limits")
    return dict(characters=tree.chars, blocks_estimate=tree.count, depth=tree.depth, media=tree.media,
                multipart=sorted(tree.parts), custom_emoji_ids=tree.icons)
