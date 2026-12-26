# Telegram Rich HTML

Build and debug Telegram bot messages with a Persian-first agent skill. Prepare Rich HTML, classic text, photo captions, draft previews and edits. Validate keyboard actions, media bindings, maps, tables and custom emoji offline with Python 3.10+ and the standard library.

## شروع سریع

پوشهٔ `telegram-rich-html` را در مسیر اسکیل‌های برنامه قرار بده. برای آزمایش، از داخل همین پوشه دستور زیر را اجرا کن. در ویندوز می‌توانی به‌جای `python` از `py -3.12` استفاده کنی.

```sh
python scripts/plan.py rich assets/report.html --chat-id 123 --media assets/media.json --keyboard assets/keyboard.json
```

خروجی شامل نام متد، محتوای درخواست و گزارش اعتبارسنجی است. این دستور به توکن نیاز ندارد و چیزی ارسال نمی‌کند. شناسهٔ چت، نشانی دانلود و فایل جلد در این نمونه آزمایشی‌اند.

> با `$telegram-rich-html` یک پیام فارسی برای گزارش پیشرفت بساز. عکس، جدول و دکمهٔ «به‌روزرسانی» داشته باشد. درخواست ویرایش همین پیام را هم آماده کن و هیچ‌کدام را نفرست.

## Install from this branch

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

The CLIs never send requests. Output from the planner contains message content. Keep it private. Local checks cover a conservative HTML subset and cannot verify account permissions or client rendering. The optional network functions in `scripts/examples.py` require explicit use and server-side credentials.
