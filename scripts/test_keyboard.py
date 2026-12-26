import unittest
from copy import deepcopy

from inline_keyboard import validate_keyboard


def markup(**fields):
    return {"inline_keyboard": [[{"text": "دریافت", **fields}]]}


class KeyboardTests(unittest.TestCase):
    def test_actions_and_icons(self):
        buttons = {"inline_keyboard": [
            [{"text": "دریافت", "url": "http://example.org/a?x=1&y=2",
              "style": "primary", "icon_custom_emoji_id": "42"},
             {"text": "لغو", "callback_data": "x", "style": "danger",
              "icon_custom_emoji_id": "43"}],
            [{"text": "کپی", "copy_text": {"text": "سند"}, "style": "success"},
             {"text": "Open", "web_app": {"url": "https://example.org"},
              "icon_custom_emoji_id": "42"}],
        ]}
        original = deepcopy(buttons)
        self.assertEqual(validate_keyboard(buttons), ["42", "43", "42"])
        self.assertEqual(buttons, original)

    def test_multilingual_limits(self):
        for field, value in (("callback_data", "ب" * 30 + "👍"),
                             ("copy_text", "👍" * 256)):
            for suffix in ("", "a"):
                data = value + suffix
                if field == "copy_text":
                    data = {"text": data}
                obj = markup(**{field: data})
                if suffix:
                    self.assertRaises(ValueError, validate_keyboard, obj)
                else:
                    self.assertEqual(validate_keyboard(obj), [])

    def test_structure(self):
        for invalid in (None, {}, [], {"inline_keyboard": [], "extra": 1},
                        dict(markup(callback_data="x"), extra=True),
                        *({"inline_keyboard": rows} for rows in
                          (None, [], [None], [[]], [[1]], [("x",)]))):
            with self.subTest(invalid=invalid):
                self.assertRaises(ValueError, validate_keyboard, invalid)

    def test_bad_button(self):
        url = "https://example.org"
        for fields in ({}, dict(url=url, callback_data="x"), dict(url=url, extra=1),
                       dict(url=url, text="  "), dict(url=url, text=1),
                       dict(url=url, style="link"), dict(url=url, style=[]),
                       dict(url=url, icon_custom_emoji_id=42),
                       dict(url=url, icon_custom_emoji_id="0"),
                       dict(url=None), dict(url="javascript:x"), dict(url="https://"),
                       dict(callback_data=""), dict(callback_data=1),
                       dict(copy_text="x"), dict(copy_text={"text": ""}),
                       dict(copy_text={"text": "x", "extra": 1}),
                       dict(web_app={"url": "http://example.org"}),
                       dict(web_app={"url": url, "extra": 1})):
            with self.subTest(fields=fields), self.assertRaisesRegex(
                    ValueError, r"inline_keyboard\[0\]\[0\]"):
                validate_keyboard(markup(**fields))


if __name__ == "__main__":
    unittest.main()
