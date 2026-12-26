# Offline recipes

Run these commands from the skill root. Both CLIs accept a UTF-8 file or stdin. The planner emits an array of `{method, payload, report}` objects only after every part passes. Send only the payload to the named method through an authorized sender. Neither CLI opens a network connection or reads a token.

## Start from the Persian example

```sh
python scripts/plan.py rich assets/report.html --chat-id 123 --media assets/media.json --keyboard assets/keyboard.json
```

The sample uses a placeholder chat and an example.org link. Replace them before integration. The photo binding `cover` points to the multipart part `cover_jpeg`. Supply that part from an explicitly selected file in your uploader or replace `attach://cover_jpeg` in [media.json](../assets/media.json) with this bot's photo file ID. The CLI reads no upload bytes.

## Build an edit or preview

Use the actual HTML source in place of the filenames.

```sh
python scripts/plan.py classic notice.html --chat-id 123 --edit 42 --keyboard assets/keyboard.json
python scripts/plan.py caption caption.html --chat-id 123 --photo attach://photo_file
python scripts/plan.py caption caption.html --chat-id 123 --edit 43
python scripts/plan.py rich update.html --chat-id 123 --edit 44 --ltr --skip-entity-detection
python scripts/plan.py draft preview.html --chat-id 123 --draft-id 7
```

- Direct edits use a positive message ID. A caption edit replaces only the caption and any specified keyboard. An empty caption clears it. To keep an existing keyboard supply it explicitly. For Rich inline IDs or business connections use [the JSON planner](rich.md) and the project's sender.
- Rich and draft default to RTL for compatibility. Use `--ltr` for English. Use `--skip-entity-detection` to suppress automatic Rich links and mentions.
- Drafts need a private chat and previously uploaded media IDs in this checker. Omit the keyboard. A preview expires. See [streaming](integration.md#updates) for cancellation and finalization.
- `--keyboard` accepts an InlineKeyboardMarkup object. Each button takes plain text, optional style and icon, and one action. See [Rich formats and operations](rich.md) for supported actions including login, disabled buttons and inline queries. Verify chat eligibility separately. The image in a Rich block and the inline keyboard have independent payload fields.

## Split long content

```sh
python scripts/plan.py rich report.html --chat-id 123 --split --limit 30000
python scripts/plan.py classic notices.html --chat-id 123 --split --keyboard assets/keyboard.json
```

The optional character budget can lower the default. The planner groups whole Rich blocks and uses whitespace outside tags in plain runs. It preserves the input HTML, including separators, and never cuts inside a tag pair. Keep anchors and their targets within one independent section. If an individual block cannot stand alone or exceeds a limit, break it up at authoring time or attach a document. Review headings at page boundaries.

Only used bindings accompany each part. Inline keyboards go on the final part. In-content buttons stay where authored. No automatic splitting for edits, captions or drafts. If a real send fails midway, reconcile already delivered message IDs before resuming.

```python
# With scripts/ on sys.path
from html import escape
from plan import plans

def progress(chat_id, titles):
    html = "".join(f"<p>{escape(title)}</p>" for title in titles)
    return plans("rich", chat_id, html, split=True, limit=30000)
```

## Diagnose an entity error

For "at byte offset N", save the exact unencoded HTML string sent to Telegram in UTF-8. Preserve line endings and escaping. Even a rejected tag can be located.

```sh
python scripts/telegram_html.py locate message.html --byte-offset 17
```

`line` and `column` start at 1. `character_index` starts at 0. A nonzero `byte_in_character` means the offset falls inside a multibyte character. A leading UTF-8 BOM is removed. The command prints positions only. Check the nearby tag, entity or attribute, then validate again using the actual dialect. Explicit MessageEntity offsets use UTF-16 on the final plain text. Use `span` for those ranges.
