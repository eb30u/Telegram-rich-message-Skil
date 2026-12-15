import json
import unittest
from unittest.mock import patch
from pathlib import Path
from email.parser import BytesParser
from email.policy import default
from telegram_html import *
import examples as ex

E="5368324170671202286"
class Tests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(len(list(ex.templates(123))),8)
    def test_classic_only(self):
        for tag in ("<p>x</p>","<br>","<h1>x</h1>","<img src=\"https://example.org/x.jpg\"/>","&nbsp;","<mark>x</mark>"):
            with self.assertRaises(ValueError): check(tag,"classic")
        check('<span class="tg-spoiler">سلام</span>',"classic")
    def test_escape(self):
        plan=ex.download(1,'<b>&"ایران','https://example.org/?a=1&b=2')
        html=plan[1]["rich_message"]["html"]
        self.assertIn("&lt;b&gt;&amp;&quot;",html)
        self.assertIn("&amp;b=2",html)
        self.assertNotIn("parse_mode",plan[1])
    def test_limits(self):
        for mode,size in (("rich",32768),("classic",4096),("caption",1024)):
            check("<b>"+"&amp;"*size+"</b>",mode)
            with self.assertRaises(ValueError): check("ت"*(size+1),mode)
    def test_entities(self):
        self.assertEqual(span("ب👍سلام",2,6,"bold"),dict(type="bold",offset=3,length=4))
        self.assertEqual(span("👍",0,1,"custom_emoji",custom_emoji_id=E)["length"],2)
    def test_access(self):
        for kind in ("group","private","supergroup"):
            self.assertTrue(eligible(kind,owner_premium=True))
            self.assertFalse(eligible(kind,owner_premium=True,direct=False))
        self.assertFalse(eligible("channel",owner_premium=True))
        self.assertTrue(eligible("channel",fragment=True))
        self.assertFalse(eligible("private",owner_premium="false"))
    def test_response(self):
        self.assertEqual(inspect_result(True,[E])["state"],"unverified")
        self.assertEqual(inspect_result({"reply_to_message":{"entities":[{"custom_emoji_id":E}]}},[E])["state"],"missing")
        self.assertEqual(inspect_result({"rich_message":{"blocks":[{"text":[{"custom_emoji_id":E}]}]}},[E])["state"],"matched")
    def test_emoji(self):
        self.assertEqual(emoji("👍",E),"👍")
        self.assertEqual(check(emoji("👍",E,True))["custom_emoji_ids"],[E])
        self.assertEqual(check(f'<img src="tg://emoji?id={E}" alt="👍"/>')["custom_emoji_ids"],[E])
        self.assertRaises(ValueError,emoji,"سلام",E,True)
        self.assertRaises(ValueError,emoji,"👍",int(E),True)
    def test_bad_html(self):
        for s in ("<b>x</i>","<script>x</script>","<p style='x'>t</p>","<i>","x & y",
                  "<p><img src='https://example.com/1.jpg'/></p>","<a href='javascript:x'>x</a>",
                  "<p><tg-thinking>x</tg-thinking></p>","<details>x</details>",'<blockquote><blockquote>x</blockquote></blockquote>',
                  '<tg-time unix="10" format="rr">x</tg-time>','<tg-emoji emoji-id="123">test</tg-emoji>',
                  "<b>"*17+"x"+"</b>"*17,"<p>x</p>"*501,'<table><tr><td colspan="21">x</td></tr></table>',
                  '<img src="https://example.com/x.jpg"/>'*51,'<a href="#x">x</a>'):
            with self.subTest(s=s[:60]),self.assertRaises(ValueError): check(s)
    def test_callback(self):
        def b(n):return '<tg-button type="callback_data" data="'+'ب'*n+'">تایید</tg-button>'
        check(b(32))
        self.assertRaises(ValueError,check,b(33))
    def test_binding(self):
        src='<img src="tg://photo?id=x"/>'
        b={"id":"x","media":{"type":"photo","media":"attach://abc"}}
        self.assertEqual(check(src,"rich",[b])["multipart"],["abc"])
        for bindings in ([],[b,b],[dict(b,media={"type":"video","media":"a"})]):
            self.assertRaises(ValueError,check,src,"rich",bindings)
        self.assertRaises(ValueError,check,src,"draft",[b])
    def test_multipart(self):
        plan=next(ex.templates(1))
        mime,body=ex.encode(plan[1],{"cover":__file__})
        msg=BytesParser(policy=default).parsebytes(b"Content-Type: "+mime.encode()+b"\r\n\r\n"+body)
        parts={p.get_param("name",header="content-disposition"):p.get_payload(decode=True) for p in msg.iter_parts()}
        self.assertEqual(parts["cover"],Path(__file__).read_bytes())
        self.assertEqual(json.loads(parts["rich_message"]),plan[1]["rich_message"])
        self.assertRaises(ValueError,ex.post,plan)
    def test_lookup(self):
        with patch.object(ex,"api",return_value=[]) as api:
            ex.lookup([str(i) for i in range(1,402)])
            self.assertEqual([len(c.args[1]["custom_emoji_ids"]) for c in api.call_args_list],[200,200,1])
    def test_unavailable_id(self):
        plan=ex.download(1,"x","https://example.org/"+"x"*300,chat_type="private",owner_premium=True,sticker={"type":"custom_emoji","emoji":"👍"})
        self.assertEqual(plan[2]["custom_emoji_ids"],[])
        self.assertNotIn("copy_text",plan[1]["rich_message"]["html"])
    def test_receipt(self):
        sticker=dict(type="custom_emoji",custom_emoji_id=E,emoji="👍")
        p=ex.download(1,"x","https://example.org",chat_type="private",owner_premium=True,sticker=sticker)
        with patch.object(ex,"api",return_value={"rich_message":{"blocks":[]}}) as api:
            self.assertEqual(ex.post(p)[1]["state"],"missing")
            api.assert_called_once()
if __name__=="__main__": unittest.main()
