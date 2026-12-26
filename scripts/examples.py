"""Run without secrets for examples. No network at import or CLI execution."""
from html import escape, unescape
from http.client import HTTPSConnection
import json
import os
from pathlib import Path
import re
from secrets import token_hex
from telegram_html import build, check_id, emoji, eligible, inspect_result, require, web

def download(chat_id, name, url, *, photo=None, chat_type="unknown",
             owner_premium=False, fragment=False, sticker=None, direct=True):
    """photo is a Telegram file_id, public HTTPS URL, or attach://cover."""
    badge="✅"
    if sticker and sticker.get("emoji") and sticker.get("custom_emoji_id") and eligible(chat_type,direct=direct,owner_premium=owner_premium,fragment=fragment):
        require(sticker.get("type")=="custom_emoji","need a custom emoji sticker")
        badge=emoji(sticker["emoji"],sticker["custom_emoji_id"],True)
    url=escape(web(url))
    cover=""
    bindings=[]
    if photo:
        bindings=[{"id":"hero","media":{"type":"photo","media":photo}}]
        cover='<figure><img src="tg://photo?id=hero"/><figcaption>پیش‌نمایش فایل</figcaption></figure>'
    copy = (f'<tg-button-row><tg-button type="copy_text" text="{url}">کپی لینک</tg-button></tg-button-row>'
            if len(unescape(url))<=256 else "")
    html=(f'<h2>{badge} فایل آماده است</h2>{cover}'
          f'<p>نام فایل <code>{escape(name)}</code></p>'
          f'<tg-button-row align="center"><tg-button type="url" style="primary" url="{url}">دانلود فایل</tg-button></tg-button-row>'
          f'<details><summary>اگر دانلود شروع نشد</summary><p>لینک را در مرورگر باز کن.</p>'
          f'{copy}</details>')
    return build("rich",chat_id,html,bindings)

def templates(chat):
    yield download(chat,"فصل ۷ & ۸.pdf","https://example.org/book?a=1&b=2",photo="attach://cover")
    yield build("classic",chat,'<b>لینک منقضی شده</b>\nفایل را دوباره بفرست تا لینک تازه بسازم.')
    yield build("caption",chat,'<b>جلد فصل هفتم</b>\n<tg-spoiler>نسخهٔ رنگی</tg-spoiler>',photo="PHOTO_FILE_ID")
    yield build("rich",chat,'<h2>ترجمهٔ فصل هفتم</h2><p>دو بخش از سه بخش آماده است.</p>'
        '<table striped compact><tr><th>بخش</th><th>وضعیت</th></tr>'
        '<tr><td>۱ و ۲</td><td>آماده</td></tr><tr><td>۳</td><td>در حال ترجمه</td></tr></table>'
        '<tg-button-row><tg-button type="callback_data" data="job:7:refresh">به‌روزرسانی</tg-button></tg-button-row>')
    yield build("rich",chat,'<h2>آموزش</h2><ol><li>فایل را بفرست.</li><li>زبان را انتخاب کن.</li></ol>'
        '<blockquote expandable>حجم فایل روی زمان پردازش اثر دارد.</blockquote><hr/><footer>راهنمای ترجمه</footer>')
    yield build("rich",chat,'<h2>محاسبهٔ پیشرفت</h2><tg-math-block>p=100 \\times n/N</tg-math-block>'
        '<pre><code class="language-python">if n &lt; total:\n    print(n)</code></pre>')
    yield build("draft",chat,'<p>ترجمهٔ بخش سوم شروع شد.</p><tg-thinking>در حال ترجمه…</tg-thinking>',draft_id=7)
    yield build("rich",chat,'<h2>مقایسهٔ جلدها</h2><tg-slideshow><img src="tg://photo?id=a"/>'
        '<img src="tg://photo?id=b"/><figcaption>دو طرح پیشنهادی</figcaption></tg-slideshow>',
        [{"id":k,"media":{"type":"photo","media":"PHOTO_"+k}} for k in ("a","b")])

def encode(payload,files):
    """files is an explicit mapping of trusted upload part names to local paths."""
    dump=lambda o:json.dumps(o,ensure_ascii=False).encode()
    if not files:
        return "application/json",dump(payload)
    boundary=token_hex(24)
    body=bytearray()
    def part(k,value,filename=""):
        require(re.fullmatch("[a-zA-Z0-9_-]+",k),"bad part name")
        hdr=f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"'
        if filename:
            hdr+=f'; filename="{filename}"\r\nContent-Type: application/octet-stream'
        body.extend((hdr+'\r\n\r\n').encode()+value+b'\r\n')
    for k,v in payload.items():
        part(k,v.encode() if isinstance(v,str) else dump(v))
    for k,path in files.items():
        require(k not in payload,"part name conflicts with parameter")
        ext=Path(path).suffix
        require(re.fullmatch(r"\.[a-zA-Z0-9]{1,8}",ext),"use a file extension")
        part(k,Path(path).read_bytes(),"upload"+ext)
    body.extend(f"--{boundary}--\r\n".encode())
    return f"multipart/form-data; boundary={boundary}",bytes(body)

def api(method,payload,files=None):
    """Explicit network operation. Keep TELEGRAM_BOT_TOKEN server-side."""
    require(method in {"getStickerSet","getCustomEmojiStickers","sendRichMessage",
        "sendMessage","sendPhoto","editMessageText","editMessageCaption","editEphemeralMessageText",
        "sendRichMessageDraft"},"unsupported method")
    token=os.environ["TELEGRAM_BOT_TOKEN"]
    require(re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+",token),"invalid token format")
    mime,body=encode(payload,files)
    conn=HTTPSConnection("api.telegram.org",timeout=45)
    try:
        conn.request("POST",f"/bot{token}/{method}",body,{"Content-Type":mime})
        response=json.loads(conn.getresponse().read())
    finally:
        conn.close()
    if not response.get("ok"):
        raise RuntimeError(response.get("error_code"),str(response.get("description","")).replace(token,"***"),
                           response.get("parameters",{}).get("retry_after"))
    return response["result"]

def pack(name):
    require(re.fullmatch("[A-Za-z0-9_]+",name),"supply the pack short name")
    s=api("getStickerSet",{"name":name})
    require(s.get("sticker_type")=="custom_emoji","wrong set type")
    return [x for x in s["stickers"] if x.get("custom_emoji_id") and x.get("emoji")]

def lookup(values):
    values=list(dict.fromkeys(values))
    for value in values:
        check_id(value)
    return {e["custom_emoji_id"]:e for i in range(0,len(values),200)
        for e in api("getCustomEmojiStickers",{"custom_emoji_ids":values[i:i+200]})}

def post(plan,files=None):
    """Call only for the approved chat. No retries or secondary messages."""
    method,payload,report=plan
    expected=set(report["multipart"])
    if method=="sendPhoto" and payload["photo"].startswith("attach://"):
        expected.add(payload["photo"][9:])
    require(set(files or {})==expected,"missing or extra upload part")
    message=api(method,payload,files)
    return message,inspect_result(message,report["custom_emoji_ids"])

if __name__=="__main__":
    print(json.dumps(list(templates(123)),ensure_ascii=False,indent=2))
