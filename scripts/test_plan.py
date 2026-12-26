"""Exercise full request plans and the CLI without network access."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import examples
from plan import plans
from telegram_html import build, check, inspect_result, locate

KEYS = {"inline_keyboard": [[{"text": "باز کردن", "callback_data": "open:1",
                             "icon_custom_emoji_id": "123"}]]}


def binding(name):
    return {"id": name, "media": {"type": "photo", "media": "attach://" + name}}


class PlanTests(unittest.TestCase):
    def test_locate_inside_and_after_emoji(self):
        source = "سلام\r\n📚<bad>"
        self.assertEqual(locate(source, 12), dict(byte_offset=12, line=2, column=1,
                                                  character_index=6, byte_in_character=2))
        self.assertEqual(locate(source, 14)["column"], 2)
        self.assertEqual(locate(source, 19)["character_index"], len(source))
        for n in (-1, 20):
            self.assertRaises(ValueError, locate, source, n)

    def test_rich_edit(self):
        method, payload, report = build("rich", 1, "<p>Text</p>", message_id=12,
                                        is_rtl=False, skip_entity_detection=True,
                                        reply_markup=KEYS)
        self.assertEqual(method, "editMessageText")
        self.assertEqual(payload, {"chat_id": 1, "message_id": 12, "reply_markup": KEYS,
                                   "rich_message": {"html": "<p>Text</p>", "is_rtl": False,
                                                    "skip_entity_detection": True}})
        self.assertEqual(report["custom_emoji_ids"], ["123"])
        self.assertEqual(inspect_result(payload, ["123"])["state"], "matched")

    def test_classic_and_caption_edits(self):
        for mode, field, method in (("classic", "text", "editMessageText"),
                                     ("caption", "caption", "editMessageCaption")):
            source = "" if mode == "caption" else "<b>ویرایش</b>"
            plan = build(mode, 1, source, message_id=5)
            expected = {"chat_id": 1, "message_id": 5, "parse_mode": "HTML", field: source}
            self.assertEqual(plan[:2], (method, expected))
            with patch.object(examples, "api", return_value=True) as api:
                self.assertEqual(examples.post(plan)[1]["state"], "unverified")
                api.assert_called_once_with(method, expected, None)

    def test_caption_upload(self):
        request = build("caption", 1, "", photo="attach://cover")
        self.assertEqual(request[2]["multipart"], ["cover"])
        for photo in ("attach://", "attach://chat_id", "file:///tmp/photo.png", "attach://a/b"):
            self.assertRaises(ValueError, build, "caption", 1, "x", photo=photo)

    def test_reject_incompatible_options(self):
        for mode, opts in [
            ("rich", dict(photo="id")), ("classic", dict(is_rtl=False)),
            ("classic", dict(skip_entity_detection=True)), ("rich", dict(message_id=True)),
            ("classic", dict(message_id=0)), ("draft", dict(draft_id=0)),
            ("draft", dict(draft_id=1, reply_markup=KEYS)),
            ("caption", dict(message_id=2, photo="id")),
            ("draft", dict(draft_id=2, message_id=7)), ("rich", dict(draft_id=2)),
            ("rich", dict(split=True, message_id=2)), ("caption", dict(split=True)),
            ("classic", dict(limit=20)), ("rich", dict(split=True, limit=32769)),
        ]:
            with self.subTest(mode=mode, opts=opts), self.assertRaises(ValueError):
                plans(mode, 1, "x", **opts)

    def test_split_preserves_emoji_and_markup(self):
        source = "<b>می‌روم 👩🏽‍💻</b>\n" + "📘 &amp; کتاب " * 500
        results = plans("classic", 1, source, split=True, reply_markup=KEYS)
        self.assertGreater(len(results), 1)
        self.assertEqual("".join(p["text"] for _, p, _ in results), source)
        self.assertEqual([i for i, (_, p, _) in enumerate(results) if "reply_markup" in p],
                         [len(results)-1])
        for _, payload, report in results:
            self.assertEqual(report["characters"], check(payload["text"], "classic")["characters"])

    def test_split_rich_media(self):
        def section(key):
            return (f'<figure><img src="tg://photo?id={key}"/>'
                    '<figcaption>الف &amp; ب</figcaption></figure>')
        source = section("a") + section("b") + section("a")
        results = plans("rich", 1, source, [binding("b"), binding("a")], split=True, limit=7)
        self.assertEqual(len(results), 3)
        for key, (_, payload, report) in zip("aba", results):
            self.assertEqual(payload["rich_message"], {"html": section(key), "is_rtl": True,
                                                       "media": [binding(key)]})
            self.assertEqual(report["multipart"], [key])

    def test_split_by_nontext_limits(self):
        for tag, count in (("<p>x</p>", 500), ('<img src="https://example.org/a.jpg"/>', 50)):
            results = plans("rich", 1, tag * (count + 1), split=True)
            self.assertEqual([p["rich_message"]["html"] for _, p, _ in results],
                             [tag * count, tag])

    def test_fail_without_partial_output(self):
        for source in ("<p>a</p><p>too long</p>", "<p>a</p><script>x</script>",
                       '<p><a href="#n">a</a></p><p><tg-reference name="n">bb</tg-reference></p>'):
            self.assertRaises(ValueError, plans, "rich", 1, source, split=True, limit=2)

    def test_draft_and_gallery(self):
        for source in ('<img src="https://example.org/img.jpg"/>',
                       '<tg-collage><figcaption>x</figcaption></tg-collage>',
                       '<tg-slideshow><figcaption>x</figcaption><img src="https://example.org/a"/></tg-slideshow>',
                       '<a href="https://:secret@example.org">test</a>'):
            self.assertRaises(ValueError, check, source, "draft")
        self.assertEqual(build("draft", 1, "<p>در صف</p>", draft_id=-1)[0], "sendRichMessageDraft")
        for chat in (True, 0, -123, "@channel"):
            self.assertRaises(ValueError, build, "draft", chat, "<p>x</p>", draft_id=7)

    def test_map_and_table(self):
        markup = ('<figure><tg-map lat="35.7" long="51.4" zoom="12"/>'
                  '<figcaption>تهران</figcaption></figure>'
                  '<table><tr><td rowspan="2">A</td><td>B</td></tr><tr><td>C</td></tr></table>')
        self.assertEqual(check(markup)["media"], 1)
        for invalid in (markup.replace('zoom="12"', 'zoom="25"'),
                        markup.replace('<td>C', '<td colspan="20">C'),
                        '<p><tg-map lat="0" long="1"/></p>'):
            self.assertRaises(ValueError, check, invalid)

    def test_invalid_media_objects(self):
        for media in ({}, None, [None], [{"id": 1, "media": {}}], [{"id": "x", "media": None}]):
            self.assertRaises(ValueError, check, "x", "rich", media)

    def test_cli_bom_and_json(self):
        command = [sys.executable, str(Path(__file__).with_name("plan.py")), "rich", "--chat-id", "42"]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "keys.json"
            path.write_text(json.dumps(KEYS), encoding="utf-8-sig")
            data = "<p>برنامه</p>".encode("utf-8-sig")
            result = subprocess.run(command + ["--keyboard", str(path), "--edit", "8"],
                                    input=data, capture_output=True, check=True)
            request, = json.loads(result.stdout)
            self.assertEqual(request["payload"]["rich_message"]["html"], "<p>برنامه</p>")
            self.assertEqual(request["payload"]["reply_markup"], KEYS)
            self.assertEqual(request["payload"]["chat_id"], 42)
            self.assertEqual(request["method"], "editMessageText")
        bad = subprocess.run(command + ["--split", "--limit", "3"], input=data, capture_output=True)
        self.assertNotEqual(bad.returncode, 0)
        self.assertFalse(bad.stdout)
        self.assertNotIn(b"Traceback", bad.stderr)


if __name__ == "__main__":
    unittest.main()
