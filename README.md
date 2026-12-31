# Telegram Rich HTML

Preview Persian Telegram messages locally, inspect the JSON and validate it before sending. The Python 3.10+ tools use only the standard library.

[Install](#install) · [Command reference](#choose-a-task) · [Offline examples](references/offline.md) · [API integration](references/integration.md)

## از پیش‌نمایش تا JSON

<p align="center">
  <img src="docs/images/weekly-preview.png" width="49%" alt="پیش‌نمایش فارسی گزارش هفتگی با نمودار">
  <img src="docs/images/weekly-json.png" width="49%" alt="ساختار JSON همان گزارش در گالری آفلاین">
</p>

گالری را از پوشهٔ دانلودشده باز کنید. «گزارش هفتگی» را انتخاب کنید و بین «پیش‌نمایش» و «کد JSON» جابه‌جا شوید. با «کپی JSON» می‌توانید همین پیام را در پروژهٔ خودتان ویرایش کنید.

## ۲۰ قالب فارسی ریچ‌مسیج

[گالری آفلاین](assets/gallery.html) · [فهرست قالب‌ها و فایل‌های لازم](references/templates.md) · [راهنمای فنی](references/rich.md)

برای پیش‌نمایش، کپی یا ذخیرهٔ JSON هر قالب، فایل `assets/gallery.html` را از بستهٔ دانلودشده در مرورگر باز کنید. نمایش گالری تقریبی است و دکمه‌های ربات در آن پیامی نمی‌فرستند.

برای گزارش هفتگی، نمودار و فایل CSV واقعی با داده‌های نمونه داخل بسته‌اند. راهنمای حالت شب هم یک [انیمیشن کوتاه](assets/sample/night.mp4) دارد. برای بقیهٔ نمونه‌ها، فایل‌ها، شناسه‌ها، آدرس‌ها و دکمه‌ها را طبق راهنما جایگزین کنید.

![نمودار تعداد صفحات بازبینی‌شده در هفت روز](assets/sample/pages.png)

## شروع سریع

پوشهٔ `telegram-rich-html` را در مسیر اسکیل‌های برنامه قرار بده. برای آزمایش، از داخل همین پوشه دستور زیر را اجرا کن. در ویندوز می‌توانی به‌جای `python` از `py -3.12` استفاده کنی.

```sh
python scripts/rich_message.py --list
python scripts/rich_message.py --template weekly --chat-id 123 --sample-files
python scripts/rich_message.py --template motion --chat-id 123 --sample-files
```

خروجی شامل نام متد، محتوای درخواست و گزارش اعتبارسنجی است. این دستور به توکن نیاز ندارد و چیزی ارسال نمی‌کند. شناسهٔ چت در این نمونه‌ها آزمایشی است.

> با `$telegram-rich-html` یک پیام فارسی برای گزارش پیشرفت بساز. عکس، جدول و دکمهٔ «به‌روزرسانی» داشته باشد. درخواست ویرایش همین پیام را هم آماده کن و هیچ‌کدام را نفرست.

## Install

Run in the agent's skills directory or extract the ZIP there. Keep `SKILL.md` at the root of `telegram-rich-html`.

```sh
git clone https://github.com/eb30u/Telegram-rich-message-Skil.git telegram-rich-html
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
