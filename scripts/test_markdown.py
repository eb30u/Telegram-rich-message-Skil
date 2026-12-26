"""Use the actual HTML, multipart and draft validators on Rich Markdown inputs."""
from copy import deepcopy
import unittest

from rich_markdown import check_markdown


def binding(key, kind="photo", file_id="FILE_ID"):
    return {"id": key, "media": {"type": kind, "media": file_id}}


class MarkdownTests(unittest.TestCase):
    def test_uploads_and_caption(self):
        media = [binding("p_2", file_id="attach://picture"), binding("v-1", "video")]
        original = deepcopy(media)
        report = check_markdown('![](tg://photo?id=p_2 "متن & تصویر")\n![](tg://video?id=v-1)', media)
        self.assertEqual(report["media"], 2)
        self.assertEqual(report["multipart"], ["picture"])
        self.assertGreaterEqual(report["characters"], len("متن & تصویر"))
        self.assertIn("approximate", report["warnings"][0])
        self.assertEqual(media, original)

    def test_audio_document_public(self):
        source = "![](tg://audio?id=m)\n![](tg://document?id=d)\n![](https://example.org/a.jpg?x=1&y=2)"
        media = [binding("m", "voice_note"), binding("d", "document")]
        self.assertEqual(check_markdown(source, media)["media"], 3)

    def test_inline_exceptions(self):
        report = check_markdown("نتیجه ![👍](tg://emoji?id=123) در ![اکنون](tg://time?unix=123&format=r)")
        self.assertEqual(report["custom_emoji_ids"], ["123"])
        self.assertEqual(report["media"], 0)

    def test_mixed_html(self):
        source = ("<details><summary>**More**</summary>کد</details>\n"
                  "<tg-collage>\n![](tg://photo?id=a)\n</tg-collage>\n"
                  "<tg-slideshow>\n![](tg://video?id=v)\n</tg-slideshow>")
        self.assertEqual(check_markdown(source, [binding("a"), binding("v", "animation")])["media"], 2)

    def test_code_is_literal(self):
        source = ("1 < 2 & 3 > 1, R&D\n`![](tg://photo?id=missing)` and ``<script>``\n"
                  "```python\n![](tg://photo?id=missing)\nif a < b and c > d:\n```\n"
                  "~~~\n![](file:///demo)\n~~~")
        self.assertEqual(check_markdown(source)["media"], 0)

    def test_bad_markers(self):
        for text in ('See ![photo](tg://photo?id=a)', '![](tg://photo?id=a) tail',
                     '![](https://example.org/a) text', '![](tg://photo?id=a&id=b)',
                     '![](tg://photo?id=a "missing)', '![](tg://time?unix=abc)',
                     '![](tg://photo?id=a', '<script>alert(1)</script>', '```\nnot closed'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                check_markdown(text, [binding("a")] if "photo?id=a" in text else [])

    def test_bad_destinations(self):
        for url in ("javascript:alert(1)", "data:image/png;base64,AAAA", "ftp://example.org/a.jpg",
                    "attach://file", "tg://sticker?id=a", "tg://photo", "tg://photo?id=",
                    "https://user:private@example.org/a"):
            with self.subTest(url=url), self.assertRaises(ValueError) as error:
                check_markdown(f"![]({url})")
            self.assertNotIn("private", str(error.exception))

    def test_restrictions(self):
        for opts in (dict(draft=True), dict(reuse_only=True)):
            with self.assertRaises(ValueError):
                check_markdown("![](https://example.org/a.jpg)", **opts)
            with self.assertRaises(ValueError):
                check_markdown("![](tg://photo?id=a)", [binding("a", file_id="attach://x")], **opts)
            self.assertEqual(check_markdown("![](tg://photo?id=a)", [binding("a")], **opts)["media"], 1)
        self.assertRaises(ValueError, check_markdown, "<tg-thinking>در صف</tg-thinking>")
        check_markdown("<tg-thinking>در صف</tg-thinking>", draft=True)

    def test_empty_and_long(self):
        for bad in ("", "   \n\t", None, 123, "x" * 32769):
            with self.assertRaises(ValueError):
                check_markdown(bad)

    def test_bindings(self):
        for media in ([], [binding("b")], [binding("a", "audio")], [binding("a"), binding("b")]):
            with self.assertRaises(ValueError):
                check_markdown("![](tg://photo?id=a)", media)


if __name__ == "__main__":
    unittest.main()
