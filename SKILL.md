---
name: telegram-rich-html
description: "Build and debug Telegram Rich HTML, Rich Markdown, native JSON blocks, classic bot HTML and captions. Merge Persian game localization announcements, screenshots and download posts (فارسی‌ساز بازی، فارسی‌باز، ادغام پست و عکس نمونه). Use for sendRichMessage, Persian RTL posts, galleries, multipart uploads, inline keyboards, custom emoji, streaming drafts, TDLib and Telegram parse errors (ریچ مسیج، دکمه شیشه‌ای، خطای پارس)."
---

# Telegram Rich HTML

## Start from the requested message

- For Persian game releases and forwarded screenshot batches, read [game localization posts](references/game-posts.md). Group by game and release, inspect the images, preserve the channel's announcement voice and use the nine `game-*` layouts or the offline composer. Keep links, hashtags and media specific to the new release.

- For a design or working example pick a [Persian template](references/templates.md). Use the [offline gallery](assets/gallery.html) to preview samples or copy JSON when requested. Its layout is illustrative. The weekly report ships with a chart and CSV. The night-mode guide ships with a silent MP4 animation. For a ready-to-upload mixed group, choose `collage` (Kashan, two photos and a video) or `slideshow` (Tehran bazaar, three photos and a video, followed by a map). Use `--sample-files` to check the bundled files. Keep photo credits with the samples. Distinguish included files from sample IDs, URLs, destinations and unimplemented callbacks.
- For Rich Markdown, native blocks, mixed uploads, inline results, ephemeral replies, advanced buttons or method options use [Rich formats and operations](references/rich.md). Keep existing authored Markdown intact. For structured data use typed blocks to keep literal text separate from markup. For large HTML, split only at independent boundaries.
- Ask for a missing media file or file ID only when a real send depends on it. In a draft, identify each required upload, its type and its multipart name. Keep a figure beside the text it illustrates. Use a collage for comparison and a slideshow for a sequence.

## Choose the outgoing operation

Inspect the actual sender, installed SDK, chat type, existing handler and desired result. Preserve the user's transport when fixing a broken payload. Check [integration](references/integration.md) for aiogram, grammY, TDLib user sessions, native blocks, inline edits, business sends and streaming.

| Intent | Method and content |
|---|---|
| Notice or simple formatting | `sendMessage` with `text` and `parse_mode: "HTML"` |
| Photo with a caption | `sendPhoto` with `photo`, `caption` and HTML mode |
| Headings, tables, maps, embedded files, collapsible details or explicit RTL | `sendRichMessage` with `rich_message.html`. Set `rich_message.is_rtl` for Persian. Omit `text` and `parse_mode`. Use exactly one of HTML, Markdown or blocks. |
| Change an existing message | `editMessageText` with classic or Rich content. Use `editMessageCaption` for a caption. Keep the target ID and explicitly preserve any required keyboard. |
| Inline result or short-lived response | Wrap the input in `InputRichMessageContent` for inline queries. For ephemeral messages, send with `ephemeral_message_parameters` and edit with `editEphemeralMessageText`. |
| Stream a private preview | `sendRichMessageDraft` with stable nonzero draft ID. On normal completion send the final message once, without draft-only tags. |

## Compose for the reader

- For Persian text in generated charts, covers and videos, use a Persian typeface such as Vazirmatn with RTL shaping and language `fa`. Verify ی, ک, ۴, ۵, ۶ and نیم‌فاصله at phone size. Keep identifiers and URLs verbatim. Apply fonts in the artwork or offline preview only. Telegram clients choose the font for message text.
- Lead with the result or next action. In Persian use نیم‌فاصله, keep filenames and identifiers intact in `code` and avoid decorative spacing. Make each button describe its effect. Keep callback handlers, routing, localization and reply targets intact.
- Use [formatting and media](references/formatting.md) for tag rules, anchors, file bindings and limits. Escape inserted values once. Use raw URLs in JSON fields and escape them in HTML attributes. Validate destinations against the project's allowlist.
- For custom emoji or keyboard icons, follow [emoji access and lookup](references/emoji.md). Prefer matching Unicode when access or the ID is unknown. Check returned IDs on both sends and edits.
- When implementing, separate the view builder from transport. For a sample, give the method, payload, substitutions and any required handler or upload. A working [Persian template](assets/report.html) has a photo, collapsible table and [keyboard](assets/keyboard.json).
- For a progress edit, compare the proposed text, media and controls with the last known state. Skip an unchanged edit. When demonstrating both calls, show a real state change such as queued to ready and label sample values.

## Check offline first

Run from the skill directory with Python 3.10+ and UTF-8 input. On Windows `py -3.12` can replace `python`.

```sh
python scripts/rich_message.py --list
python scripts/rich_message.py --template weekly --sample-files --chat-id 123
python scripts/rich_message.py message.json --chat-id 123
python scripts/plan.py rich assets/report.html --chat-id 123 --media assets/media.json --keyboard assets/keyboard.json
python scripts/telegram_html.py classic message.html
```

See [offline recipes](references/offline.md) for edits, long responses, RTL/LTR, drafts, keyboards and locating a parser byte offset. The planner prints complete request data, so keep private output local. Run project tests for integration changes. For unsupported constructs or a version mismatch, verify against [official references](references/evidence.md) and the installed SDK. The checker targets Bot API 10.5. Rich Markdown lint and size counts are estimates. Validate project-specific options separately.

## Verify the outcome

Keep a drafting request offline. Send or edit only for an authorized destination. Never log tokens. Check the API result, actual media, keyboard, emoji and client rendering where possible. A Boolean result leaves rendering unverified. After a timeout or a missing emoji, check the existing message before any retry. Report what was validated, any fallback, and what remains unverified in the user's language.
