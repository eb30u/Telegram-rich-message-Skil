import unittest
from game_post import build
from rich_message import check_rich


class GamePostTests(unittest.TestCase):
    def setUp(self):
        self.news = dict(title="نور & سایه", team="تیم فردا", platform="PC")

    def test_text_only(self):
        draft = build(self.news)
        self.assertNotIn("رایگان", draft["html"])
        self.assertNotIn("media", draft)
        self.assertIn("نور &amp; سایه", draft["html"])

    def test_mixed(self):
        post = build(
            dict(
                self.news,
                shots=[{}, dict(kind="video", file_id="VID1"), {}],
                free=True,
                notice="PS4 بعداً",
                layout="collage",
                actions=[dict(label="دریافت", url="https://example.org/a?x=1&y=2")],
            )
        )
        self.assertIn("tg-collage", post["html"])
        self.assertIn("رایگان", post["html"])
        self.assertIn("&amp;y=2", post["html"])
        self.assertEqual(set(check_rich(post)["multipart"]), {"shot_1", "shot_3"})
        self.assertEqual(post["media"][1]["media"]["media"], "VID1")

    def test_single_and_multiple(self):
        self.assertIn("<figure>", build(dict(self.news, shots=[{}]))["html"])
        self.assertIn("<tg-slideshow>", build(dict(self.news, shots=[{}, {}]))["html"])

    def test_bad_input(self):
        for patch in [
            dict(price="۱۰۰ تومان", free=True),
            dict(title=""),
            dict(shots=[dict(kind="document")]),
            dict(actions=[dict(label="نام")]),
        ]:
            with self.assertRaises(ValueError):
                build({**self.news, **patch})
