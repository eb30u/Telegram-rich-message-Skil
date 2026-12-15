---
name: telegram-rich-html
description: "Design, implement and debug Telegram Rich HTML and classic HTML, Persian RTL bot UI, photo and file messages, custom Premium emoji, keyboards, captions, streaming, edits and TDLib user sessions. Use for ریچ مسیج، پیام تلگرام، ایموجی پریمیوم، دکمه شیشه‌ای، سلف‌بات, sendRichMessage, parse_mode, entity errors or Telegram bot output in any language."
---

# Telegram Rich HTML

## Choose the transport before writing markup

1. Inspect the project, dependency lock, actual sender, target chat type and direct vs inline/business path. Distinguish a Bot API token from a logged-in user. Use [accounts and SDKs](references/integration.md) for self-bots, TDLib, aiogram and grammY. Never infer owner Premium from the recipient.
2. For requested Rich HTML, structured layouts, documents among paragraphs, tables, or RTL control, prefer `sendRichMessage` with `rich_message: {html: ..., is_rtl: true}` for Persian. Supply exactly one of html, markdown, blocks. Omit parse_mode and text. For simple notices use `sendMessage` with text and HTML parse_mode. Use `sendPhoto` for a conventional image and caption. Keep the original intent when repairing a payload.
3. Read [formatting and media](references/formatting.md) before building. Choose one main action. Show outcome first, keep IDs and filenames isolated, collapse secondary detail. Use real Persian نیم‌فاصله. Avoid padding, ASCII frames, repeated icons and decorative tables. Keep URLs and machine identifiers intact. Never insert arbitrary user HTML. Escape values once and allowlist links per project.
4. For Premium emoji, stickers, or button icons follow [custom emoji](references/emoji.md). Default to matching Unicode when authorization or ID is unknown. Compare returned message fields on sends and edits.
5. Implement in the existing code path if requested. Keep view builders separate from transport. Preserve routing, reply targets, localization, callback handlers and accessibility. Do not add mock actions or unrelated dependencies. If a user asks for samples, give real request shapes, required substitutions, minimal integration code and a fallback.

## Preflight every generated HTML example

Resolve paths relative to this skill's directory. Run Python 3.10+ locally. None of these commands contacts Telegram.

```sh
python3 scripts/examples.py
python3 scripts/test_html.py
printf '%s' '<h2>آماده شد</h2><p>فایل را دریافت کن.</p>' | python3 scripts/telegram_html.py rich
python3 scripts/telegram_html.py rich message.html --media bindings.json
```

Use `classic`, `caption`, `rich` or `draft`. The optional JSON file is the inner media array. For native blocks validate against the SDK or the exact official schema. Use `scripts/telegram_html.py` for escaping helpers, UTF-16 spans, eligibility, validation and response comparison. Use `scripts/examples.py` for eight sample requests, lookup, JSON and multipart transport. When importing, place both modules together on the Python path. Tests mock I/O. Run project tests too.

Treat preflight as a conservative subset. Count estimates, Unicode shape and URL syntax cannot certify Telegram parsing, safety, pack availability, credentials, permissions, layout or successful delivery. Diagnose unsupported valid constructs using [formatting](references/formatting.md) and current docs. Avoid rewriting valid project features solely to fit this checker.

## Verify and report

Use only an authorized destination for a live test. Keep credentials and chat contents out of logs. When sending is outside scope, return a dry run. On real sends verify `ok`, returned content, media, keyboard and custom emoji IDs. Inspect mobile rendering if available. A Boolean result cannot prove rendering. Never silently double-post on timeout or emoji degradation. Explain any fallback or unverified point in the user's language.

Use [evidence and troubleshooting](references/evidence.md) for version changes, known edit issues and a test matrix. Refresh official documentation for changing capabilities. Baseline is Bot API 10.5.
