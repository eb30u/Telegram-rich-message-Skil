"""Contract and integration tests for Rich input, operations and prepared uploads."""
import csv
import json
import re
import subprocess
import sys
import unittest
from copy import deepcopy
from email.parser import BytesParser
from email.policy import default
from pathlib import Path

import examples
from inline_keyboard import ACTIONS
from rich_blocks import BLOCKS, TEXT
from rich_message import (DRAFT, EDIT, EPHEMERAL, INLINE, SAMPLE_FILES, SEND, TEMPLATES,
                          check_rich, load_json, request, verify_uploads)

PHOTO = {"type": "photo", "photo": {"type": "photo", "media": "PHOTO_123"}}
PARA = {"type": "paragraph", "text": "سلام"}
EMOJI = {"type": "custom_emoji", "custom_emoji_id": "5368324170671202286", "alternative_text": "👍"}
BUTTON = {"text": ["دانلود", EMOJI], "callback_data": "get:1", "style": "link"}
MSG = {"html": "<p>آماده</p>", "is_rtl": True}


class RichTests(unittest.TestCase):
    def test_native_block_coverage(self):
        cases = {
            "paragraph": {"text": "x"}, "heading": {"text": "x", "size": 2},
            "pre": {"text": "if a < b:", "language": "python"}, "footer": {"text": "پایان"},
            "divider": {}, "anchor": {"name": "start"},
            "mathematical_expression": {"expression": "a+b"},
            "list": {"items": [{"type": "a", "value": 1, "blocks": [PARA]}]},
            "blockquote": {"blocks": [PARA], "credit": "credit"},
            "expandable_blockquote": {"blocks": [PARA]},
            "pullquote": {"text": "quote"}, "collage": {"blocks": [PHOTO, PHOTO]},
            "slideshow": {"blocks": [PHOTO, PHOTO], "caption": {"text": "دو عکس"}},
            "table": {"cells": [[{"align": "center", "valign": "top", "text": "A"}]]},
            "details": {"blocks": [PARA], "summary": "جزئیات", "is_open": True},
            "map": {"location": {"latitude": 35.7, "longitude": 51.4}, "zoom": 12},
            "buttons": {"buttons": [BUTTON]}, "thinking": {"text": "در صف"},
        }
        for kind in ("video", "document", "audio", "voice_note", "animation", "photo"):
            cases[kind] = {kind: {"type": kind, "media": "example_file_id"}}
        self.assertEqual(set(cases), set(BLOCKS))
        combined = [dict(type=kind, **args) for kind, args in cases.items()]
        stats = check_rich({"blocks": combined}, draft=True)
        self.assertEqual(stats["media"], 10)
        self.assertEqual(stats["custom_emoji_ids"], [EMOJI["custom_emoji_id"]])
        self.assertRaises(ValueError, check_rich, {"blocks": combined})

    def test_rich_text_coverage(self):
        labels = {kind: {"text": "x"} for kind in
                  "bold italic underline strikethrough spoiler subscript superscript marked code".split()}
        labels.update({
            "date_time": {"text": "now", "unix_time": 123, "date_time_format": "r"},
            "text_mention": {"text": "A", "user": {"first_name": "A", "is_bot": False, "id": 1}},
            "custom_emoji": EMOJI, "mathematical_expression": {"expression": "x^2"},
            "url": {"text": "x", "url": "https://example.org"}, "email_address":
            {"text": "contact", "email_address": "me@example.org"},
            "phone_number": {"text": "contact", "phone_number": "+12025550123"},
            "bank_card_number": {"text": "demo", "bank_card_number": "0000000000000000"},
            "ton_address": {"text": "demo", "address": "SAMPLE_ADDRESS"},
            "mention": {"text": "@demo", "username": "demo"},
            "hashtag": {"text": "#tag", "hashtag": "tag"},
            "cashtag": {"text": "$USD", "cashtag": "USD"},
            "bot_command": {"text": "/start", "bot_command": "/start"},
            "button": {"button": BUTTON}, "anchor": {"name": "a"},
            "anchor_link": {"text": "go", "anchor_name": "a"},
            "reference": {"text": "note", "name": "n"},
            "reference_link": {"text": "read", "reference_name": "n"},
        })
        self.assertEqual(set(labels), set(TEXT))
        text = [{**args, "type": kind} for kind, args in labels.items()]
        stats = check_rich({"blocks": [dict(PARA, text=text)]})
        self.assertEqual(stats["custom_emoji_ids"], [EMOJI["custom_emoji_id"]]*2)

    def test_action_coverage_in_both_syntaxes(self):
        cases = {
            "url": ('url="tg://user?id=77"', "tg://user?id=77"),
            "callback_data": ('data="ب" style="link"', "ب"),
            "copy_text": ('text="کپی"', {"text": "کپی"}),
            "disabled": ("", {}),
            "web_app": ('url="https://example.org"', {"url": "https://example.org"}),
            "login_url": ('url="https://example.org" forward-text="x" request-write-access',
                          {"url": "https://example.org", "forward_text": "x", "request_write_access": True}),
            "switch_inline_query": ('query=""', ""),
            "switch_inline_query_current_chat": ('query="here"', "here"),
            "switch_inline_query_chosen_chat": ('query="a" allow-user-chats allow-group-chats',
                                                {"query": "a", "allow_user_chats": True, "allow_group_chats": True}),
        }
        self.assertEqual(set(cases), ACTIONS)
        for action, (attrs, value) in cases.items():
            with self.subTest(action=action):
                check_rich({"html": f'<p><tg-button type="{action}" {attrs}>برو</tg-button></p>'})
                check_rich({"blocks": [{"type": "buttons", "buttons": [{"text": "برو", action: value}]}]})
        for bad in ['type="login_url" url="http://example.org"', 'type="url" url="javascript:x"',
                    'type="switch_inline_query" data="bad"', 'type="disabled" url="https://example.org"']:
            self.assertRaises(ValueError, check_rich, {"html": f'<tg-button {bad}>x</tg-button>'})
        row = '<tg-button type="disabled">x</tg-button>' * 9
        self.assertRaises(ValueError, check_rich, {"html": f"<tg-button-row>{row}</tg-button-row>"})

    def test_invalid_blocks_and_limits(self):
        deep = "x"
        for _ in range(16):
            deep = {"type": "bold", "text": deep}
        for blocks in [
            [], [PARA]*501, [PHOTO]*51, [dict(PARA, text=deep)],
            [dict(PARA, text="ب"*32769)], [{"type": "unsupported"}],
            [dict(PARA, text={"type": "reference_link", "reference_name": "x", "text": "missing"})],
            [dict(PARA, text={"type": "bold"})], [dict(PARA, stray=True)],
            [{"type": "heading", "size": 7, "text": "x"}],
            [{"type": "table", "cells": [[{"align": "right", "valign": "top", "colspan": 21}]]}],
            [{"type": "map", "location": {"latitude": 10, "longitude": 181}}],
            [{"type": "list", "items": [{"is_checked": True, "blocks": [PARA]}]}],
            [{"type": "buttons", "buttons": [BUTTON]*9}],
            [{"type": "buttons", "buttons": [dict(BUTTON, text={"type": "bold", "text": "x"})]}],
            [{"type": "photo", "photo": {"type": "video", "media": "wrong"}}],
            [{"type": "collage", "blocks": [PARA]}],
        ]:
            with self.subTest(case=str(blocks)[:50]), self.assertRaises(ValueError):
                check_rich({"blocks": blocks})
        self.assertEqual(check_rich({"blocks": [PHOTO]*50})["media"], 50)

    def test_sources_and_routes(self):
        for invalid in [{}, dict(MSG, markdown="x"), {"blocks": [PARA], "media": []},
                        dict(MSG, is_rtl=1), dict(MSG, parse_mode="HTML"), {"markdown": []}]:
            self.assertRaises(ValueError, check_rich, invalid)
        for method, options in [
            (SEND, {"chat_id": "@sample", "message_thread_id": 5, "protect_content": True}),
            (SEND, {"ephemeral_message_parameters": {"callback_query_id": "id"}}),
            (DRAFT, {"draft_id": 5, "chat_id": 8, "can_stop": True, "keep_on_stop": True}),
            (EDIT, {"chat_id": 1, "message_id": 5}), (EDIT, {"inline_message_id": "abc"}),
            (EPHEMERAL, {"chat_id": 1, "receiver_user_id": 2, "ephemeral_message_id": 7}),
            (INLINE, {})]:
            m, payload, _ = request(MSG, method, **options)
            self.assertEqual((m, payload), (method, {**options, "rich_message": MSG}))
        for method, opts in [(SEND, {}), (EDIT, dict(chat_id=1)),
                             (EDIT, dict(chat_id=1, inline_message_id="x")),
                             (EPHEMERAL, dict(chat_id=1)), (INLINE, dict(chat_id=1)),
                             (DRAFT, dict(chat_id=-1, draft_id=2)),
                             (DRAFT, dict(chat_id=1, draft_id=0)),
                             (DRAFT, dict(chat_id=1, draft_id=2, keep_on_stop=True))]:
            self.assertRaises(ValueError, request, MSG, method, **opts)

    def test_reply_controls(self):
        for markup in ({"force_reply": True}, {"remove_keyboard": True, "selective": True},
                       {"keyboard": [["لغو", {"text": "راهنما", "style": "primary"}]],
                        "resize_keyboard": True}):
            self.assertEqual(request(MSG, chat_id=1, reply_markup=markup)[1]["reply_markup"], markup)
            self.assertRaises(ValueError, request, MSG, EDIT, chat_id=1, message_id=1, reply_markup=markup)
        for bad in ({"force_reply": False}, {"keyboard": [[]]},
                    {"keyboard": [[{"text": "x", "request_contact": True, "request_location": True}]]}):
            self.assertRaises(ValueError, request, MSG, chat_id=1, reply_markup=bad)

    def test_upload_restrictions_across_sources(self):
        inputs = [{"blocks": [dict(PHOTO, photo={"type": "photo", "media": "attach://x"})]},
                  {"html": '<img src="https://example.org/x.jpg"/>'},
                  {"markdown": "![](https://example.org/x.jpg)"}]
        for source in inputs:
            for method, options in [(INLINE, {}), (EDIT, {"inline_message_id": "abc"}),
                                    (DRAFT, {"chat_id": 1, "draft_id": 2})]:
                self.assertRaises(ValueError, request, source, method, **options)

    def test_self_closing_video_in_gallery_and_split(self):
        from plan import plans
        gallery = ('<tg-collage><img src="https://example.org/cover.jpg"/>'
                   '<video src="https://example.org/demo.mp4"/>'
                   '<figcaption>جلد</figcaption></tg-collage>')
        output = plans("rich", 1, gallery + "<p>پایان</p>", split=True, limit=5)
        self.assertEqual([item[2]["media"] for item in output], [2, 0])

    def test_additional_uploads(self):
        video = load_json(TEMPLATES / "cinema.json")
        self.assertEqual(check_rich(video)["multipart"], ["clip", "poster", "thumb"])
        item = video["blocks"][2]["video"]
        bound = {"html": '<video src="tg://video?id=v"></video>', "media": [{"id": "v", "media": item}]}
        self.assertEqual(check_rich(bound)["multipart"], ["clip", "poster", "thumb"])
        for invalid in (dict(thumbnail="fileid"), dict(cover="attach://clip"), dict(width=-1),
                        dict(media="file_id"), dict(caption="ignored"), dict(cover="attach://chat_id")):
            wrong = deepcopy(video)
            wrong["blocks"][2]["video"].update(invalid)
            self.assertRaises(ValueError, request, wrong, chat_id=123)

    def test_bundled_mixed_media_groups(self):
        cases = [
            ("collage", "tg-collage",
             [("img", "photo", "yard"), ("img", "photo", "ceiling"),
              ("video", "video", "rosette")]),
            ("slideshow", "tg-slideshow",
             [("img", "photo", "passage"), ("img", "photo", "nuts"),
              ("img", "photo", "carpets"), ("video", "video", "weave")]),
        ]
        for name, tag, expected in cases:
            with self.subTest(template=name):
                msg = load_json(TEMPLATES / f"{name}.json")
                ids = [media_id for _, _, media_id in expected]
                group = re.search(rf"<{tag}\b[^>]*>(.*?)</{tag}>", msg["html"], re.S)
                self.assertIsNotNone(group)
                found = re.findall(
                    r'<(img|video)\b[^>]*\bsrc="tg://(photo|video)\?id=([^"]+)"',
                    group.group(1))
                self.assertEqual(found, expected)
                if tag == "tg-slideshow":
                    self.assertLess(msg["html"].index("</tg-slideshow>"),
                                    msg["html"].index("<tg-map"))
                bindings = {entry["id"]: entry["media"] for entry in msg["media"]}
                self.assertEqual(set(bindings), set(ids))
                files = SAMPLE_FILES[name]
                self.assertEqual(set(files), set(ids))
                for _, kind, media_id in expected:
                    item = bindings[media_id]
                    self.assertEqual(item["type"], kind)
                    self.assertEqual(item["media"], f"attach://{media_id}")
                    with files[media_id].open("rb") as fh:
                        header = fh.read(12)
                    if kind == "photo":
                        self.assertEqual(header[:3], bytes.fromhex("ff d8 ff"))
                    else:
                        self.assertEqual(header[4:8], b"ftyp")
                        self.assertIs(item.get("supports_streaming"), True)
                self.assertRaises(ValueError, request, msg, INLINE)
                self.assertRaises(ValueError, request, msg, EDIT,
                                  inline_message_id="abc")

    def test_bundled_uploads_round_trip(self):
        for name, files in SAMPLE_FILES.items():
            msg = load_json(TEMPLATES / f"{name}.json")
            _, payload, report = request(msg, chat_id=123)
            self.assertEqual(set(verify_uploads(report, files)), set(files))
            self.assertRaises(ValueError, verify_uploads, report, {})
            mime, body = examples.encode(payload, files)
            parsed = BytesParser(policy=default).parsebytes(b"Content-Type: "+mime.encode()+b"\r\n\r\n"+body)
            parts = {p.get_param("name", header="content-disposition"): p.get_payload(decode=True)
                     for p in parsed.iter_parts()}
            self.assertEqual(json.loads(parts["rich_message"]), msg)
            for part, path in files.items():
                self.assertEqual(parts[part], path.read_bytes())
        with SAMPLE_FILES["weekly"]["data"].open(encoding="utf-8-sig") as f:
            self.assertEqual(sum(int(row["pages"]) for row in csv.DictReader(f)), 120)

    def test_cli(self):
        cmd = [sys.executable, str(Path(__file__).with_name("rich_message.py"))]
        for name in SAMPLE_FILES:
            proc = subprocess.run(cmd+["--template", name, "--sample-files", "--chat-id", "123"],
                                  capture_output=True, check=True)
            self.assertEqual(json.loads(proc.stdout)["report"]["upload_bytes"],
                             {k: v.stat().st_size for k, v in SAMPLE_FILES[name].items()})
        proc = subprocess.run(cmd+["--template", "motion", "--inline-result"], capture_output=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout, b"")
        self.assertNotIn(b"Traceback", proc.stderr)

    def test_every_template(self):
        templates = list(TEMPLATES.glob("*.json"))
        self.assertGreaterEqual(len(templates), 22)
        for path in templates:
            with self.subTest(template=path.name):
                msg = load_json(path)
                original = deepcopy(msg)
                op, opts = (DRAFT, dict(draft_id=7)) if path.stem == "draft" else (SEND, {})
                _, payload, report = request(msg, op, chat_id=123, **opts)
                self.assertEqual(payload["rich_message"], original)
                self.assertTrue(msg["is_rtl"])
                self.assertGreater(report["characters"], 0)
                if op == SEND:
                    self.assertEqual(request(msg, EDIT, chat_id=123, message_id=2)[2], report)


if __name__ == "__main__":
    unittest.main()
