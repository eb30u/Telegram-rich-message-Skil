# Telegram Rich HTML

Build and debug Telegram bot messages with a Persian-first agent skill. Plan Rich HTML, Rich Markdown, native JSON blocks, classic text, photo captions, draft previews, inline results and edits. Validate keyboard actions, media bindings, maps, tables and custom emoji offline with Python 3.10+ and the standard library.

## ۳۱ قالب فارسی ریچ‌مسیج

[۹ قالب خبر فارسی‌ساز بازی](references/game-posts.md) برای ادغام متن، تصاویر نمونه و مسیر دریافت در یک پیام اضافه شده است. در [گالری بازی](assets/gallery.html#game-story) جایگاه‌های `shot_1` و بعدی را با عکس‌های خودتان پر کنید. پیش‌نمایش عکس‌ها محلی است. برای ساخت JSON با تعداد عکس دلخواه از ابزار آفلاین `scripts/game_post.py` استفاده کنید.

[گالری آفلاین](assets/gallery.html) · [فهرست قالب‌ها و فایل‌های لازم](references/templates.md) · [راهنمای فنی](references/rich.md)

برای پیش‌نمایش، کپی یا ذخیرهٔ JSON هر قالب، فایل `assets/gallery.html` را از بستهٔ دانلودشده در مرورگر باز کنید. نمایش گالری تقریبی است و دکمه‌های ربات در آن پیامی نمی‌فرستند.

برای گزارش هفتگی، نمودار و فایل CSV واقعی با داده‌های نمونه داخل بسته‌اند. راهنمای حالت شب هم یک [انیمیشن کوتاه](assets/sample/night.mp4) دارد.

دو نمونهٔ دیگر را هم می‌توانید با فایل‌های داخل بسته امتحان کنید.

- [کلاژ خانهٔ بروجردی‌ها](assets/templates/collage.json) با دو عکس از کاشان و [ویدئوی شکل‌گیری شمسه](assets/sample/rosette.mp4)
- [اسلایدشوی بازار تهران](assets/templates/slideshow.json) با سه عکس، [ویدئوی نقش فرش](assets/sample/weave.mp4) و نقشهٔ بازار

[عکس‌ها و مجوزهایشان](assets/sample/CREDITS.md) را در پوشهٔ نمونه‌ها ببینید. برای بقیهٔ نمونه‌ها، فایل‌ها، شناسه‌ها، آدرس‌ها و دکمه‌ها را طبق راهنما جایگزین کنید.

![نمودار تعداد صفحات بازبینی‌شده در هفت روز](assets/sample/pages.png)

## شروع سریع

پوشهٔ `telegram-rich-html` را در مسیر اسکیل‌های برنامه قرار بده. برای آزمایش، از داخل همین پوشه دستور زیر را اجرا کن. در ویندوز می‌توانی به‌جای `python` از `py -3.12` استفاده کنی.

```sh
python scripts/rich_message.py --list
python scripts/rich_message.py --template weekly --chat-id 123 --sample-files
python scripts/rich_message.py --template motion --chat-id 123 --sample-files
python scripts/rich_message.py --template collage --chat-id 123 --sample-files
python scripts/rich_message.py --template slideshow --chat-id 123 --sample-files
```

خروجی شامل نام متد، محتوای درخواست و گزارش اعتبارسنجی است. این دستور به توکن نیاز ندارد و چیزی ارسال نمی‌کند. شناسهٔ چت در این نمونه‌ها آزمایشی است.

> با `$telegram-rich-html` یک پیام فارسی برای گزارش پیشرفت بساز. عکس، جدول و دکمهٔ «به‌روزرسانی» داشته باشد. درخواست ویرایش همین پیام را هم آماده کن و هیچ‌کدام را نفرست.

## Install

Run in the agent's skills directory or extract the ZIP there. Keep `SKILL.md` at the root of `telegram-rich-html`.

```sh
git clone --branch improve/telegram-rich-html https://github.com/eb30u/Telegram-rich-message-Skil.git telegram-rich-html
cd telegram-rich-html
python -m unittest discover -s scripts
python scripts/examples.py
```

## Choose a task

| Task | Command or guide |
|---|---|
| Check one message | `python scripts/telegram_html.py classic notice.html` |
| Locate a Telegram parser error | `python scripts/telegram_html.py locate notice.html --byte-offset 17` |
| Plan a long message | `python scripts/plan.py rich article.html --chat-id 123 --split` |
| Edit an existing caption | `python scripts/plan.py caption caption.html --chat-id 123 --edit 42` |
| Prepare a multipart upload or inline keyboard | [Offline recipes](references/offline.md) · [Persian example](assets/report.html) |
| Integrate with a sender | [Bot API, SDKs and TDLib](references/integration.md) · [Custom emoji](references/emoji.md) |
| Diagnose unsupported markup | [Formatting](references/formatting.md) · [Version notes and sources](references/evidence.md) |

The CLIs never send requests. Output from the planner contains message content. Keep it private. Checks cover all 24 native block variants, 27 typed text variants and nine Rich button actions in Bot API 10.5. Markdown lint is approximate. Local checks cannot verify account permissions or client rendering. The optional network functions in `scripts/examples.py` require explicit use and server-side credentials.
