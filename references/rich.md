# Rich message formats and delivery

Use [the template index](templates.md) to start from editable JSON. Run `python scripts/rich_message.py INPUT.json --chat-id 123`. The output includes a method, a payload and a local report. Keep the report out of the HTTP request. The module preserves input objects and adds no default formatting fields. Set `is_rtl` and `skip_entity_detection` on the message itself.

## Source selection

| Source | Good fit | How to specify media |
|---|---|---|
| `html` | Exact per-block formatting, references, figures and buttons | Public HTTP(S) in `src` or `tg://…?id=…` in `src` with a matching `media` array |
| `markdown` | Authored Markdown, footnotes, equations, developer reports | One image-style marker on its own line. Use the optional quoted title for a caption. Bind IDs as in HTML. |
| `blocks` | Structured data, raw user text, explicit entities and typed media | Nest InputMedia in the matching block. Omit top-level `media`. |

Choose exactly one. Rich Markdown differs from MarkdownV2. It supports GFM-like headings, emphasis, tables, lists, tasks, fences, quotations and footnotes, plus `==mark==`, `||spoiler||`, inline dollar math and display math. Mixed HTML works. Inside HTML blocks prefer HTML content except in details, collages and slideshows. Use `![👍](tg://emoji?id=5368324170671202286)` and `![time](tg://time?unix=1647531900&format=r)` inline. Keep media markers separate from prose. The offline linter checks media, supported mixed HTML, emoji, dates and code fences. It does not parse all Markdown links or reproduce server-side layout or counts. Use trusted Markdown and check link destinations separately.

## Explicit blocks

Look up the current [InputRichBlock](https://core.telegram.org/bots/api#inputrichblock) and [RichText](https://core.telegram.org/bots/api#richtext) schemas. Use the outgoing types. Read the compact `BLOCKS` and `TEXT` maps in [rich_blocks.py](../scripts/rich_blocks.py) for required and optional keys. They cover the 24 outgoing block variants and 27 typed text variants in Bot API 10.5. Raw strings remain literal. Combine strings and typed nodes in a flat array, nesting styles inside `text`.

- Use `heading` with size 1–6, `paragraph`, `footer`, `divider`, `pre` with optional language, `mathematical_expression` with expression, and `anchor` with name.
- A `list` carries `items`, each with child `blocks`. An ordered item can carry `type` and `value`. A checked task uses both `has_checkbox` and `is_checked`. Omit false flags typed as True. Use `details` with `summary` and child blocks.
- Both `blockquote` and `expandable_blockquote` take nested blocks. A `pullquote` takes text. All three allow credit. A `table` takes rows of `cells` with required `align` and `valign`. Its caption is RichText. A media block uses a caption object containing text and optional credit.
- Group photos and videos as `collage` or `slideshow`. A `map` needs a location. A `buttons` row holds 1–8 RichMessageButton objects. Reserve `thinking` for visible draft status.
- Use `anchor_link.anchor_name` for named destinations and `reference_link.reference_name` for notes. A text mention carries a Telegram User object. Entity-specific fields such as `email_address` or `username` are separate from the displayed text. Retain custom emoji IDs as decimal strings.

## Media

| HTML tag | Binding scheme | Allowed type |
|---|---|---|
| `img` | `tg://photo?id=key` | `photo` |
| `video` | `tg://video?id=key` | `video` or `animation` |
| `audio` | `tg://audio?id=key` | `audio` or `voice_note` |
| `tg-document` | `tg://document?id=key` | `document` |

Use separate bindings for separate files. Direct HTTP media should be publicly fetchable with the correct MIME type. Do not give Telegram a private filesystem path. Check [file transfer restrictions](https://core.telegram.org/bots/api#sending-files) for the selected method and server. A `file_id` is scoped to the sending bot. `file_unique_id` cannot be used to send. A URL in a normal link is independent of the restrictions on fetching media.

Use the outer caption because Rich ignores the nested InputMedia caption. See [cinema](../assets/templates/cinema.json) for a video with a new JPEG thumbnail, cover and starting timestamp. For a thumbnail use a distinct upload with a multipart source, less than 200 kB, at most 320×320. A cover may also be a file ID or a URL. The checker tracks all referenced parts. `--part NAME=PATH` verifies explicit local files and sizes, without MIME or codec inspection. Do not accept a path from message text.

```python
# With scripts/ on sys.path. Encode a real multipart body offline.
from rich_message import TEMPLATES, SAMPLE_FILES, load_json, request, verify_uploads
from examples import encode

method, payload, report = request(load_json(TEMPLATES / "weekly.json"), chat_id=123)
files = SAMPLE_FILES["weekly"]
sizes = verify_uploads(report, files)
content_type, body = encode(payload, files)
```

Pass nested objects as JSON fields when uploading. With existing IDs only, send one JSON object. The sample encoder buffers bytes. Use the project's streaming uploader for large files. For a live call, use only explicitly authorized files and destinations.

## Operations

```sh
python scripts/rich_message.py --template progress --chat-id 123 --edit 42
python scripts/rich_message.py --template travel --inline-edit INLINE_ID
python scripts/rich_message.py --template digest --inline-result
python scripts/rich_message.py --template draft --chat-id 123 --draft-id 7 --options draft-options.json
python scripts/rich_message.py --template quiz --options ephemeral.json
python scripts/rich_message.py --template quiz --chat-id 123 --ephemeral-edit 54 --options receiver.json
```

- Pass additional method fields in `--options`. Do not repeat CLI fields. Use numeric `message_thread_id` for a forum topic and `direct_messages_topic_id` for a direct messages topic. Keep business connection IDs, reply parameters, suggested post parameters, effects, notification and protection flags specific to the operation. Paid broadcast can spend Stars and requires explicit authorization. Never enable it by default.
- For a draft use e.g. `{"can_stop":true,"keep_on_stop":true}`. Honor the stop update. Finalize normally with a separate persistent send without the thinking block. A draft expires after about 30 seconds.
- For an ephemeral callback reply use `{"ephemeral_message_parameters":{"callback_query_id":"CALLBACK_ID"}}`. Still answer the callback. Alternatively address a user with chat ID plus an ephemeral receiver ID. For an ephemeral edit, `receiver.json` contains `{"receiver_user_id":456}`. Delivery of ephemeral events is not guaranteed.
- `--inline-result` builds an [InputRichMessageContent](https://core.telegram.org/bots/api#inputrichmessagecontent) object for a compatible inline query result. Embed its payload as `input_message_content`. It is not a standalone API method. For inline results, inline edits and drafts this checker permits only reused file IDs for media.
- The JSON planner accepts inline keyboard JSON via `--keyboard`. For a regular send it also accepts a reply keyboard, `{"remove_keyboard":true}` or `{"force_reply":true}`. Check nested request filters in the SDK. Channels and business sends cannot use those three controls. In-message buttons use the nine [RichMessageButton](https://core.telegram.org/bots/api#richmessagebutton) actions, including all three inline query switches, login, web app, disabled, URL, callback and copy. Only callback buttons permit link style. Validate private-chat, business, ephemeral and inline-mode eligibility separately. Avoid buttons that expose secrets or require unconfigured handlers.

The tool checks field combinations, common types, references, sizes and placement. Method-specific secondary objects such as suggested posts, reply metadata, User and Location are only partially checked. Verify signed-in privileges, provider-specific limits, new SDK fields, URL safety, client display and delivery separately.
