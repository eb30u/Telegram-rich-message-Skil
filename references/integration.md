# Integrate with the actual sender

## Bot API

Verify deployed Bot API and library versions separately. Rich send arrived in 10.1, explicit media and blocks in 10.2, document and button blocks in 10.3. For unsupported SDK wrappers call the current official HTTPS method from the existing server-side client or upgrade compatibly. Check self-hosted Bot API versions. Do not quietly discard complex content. Choose a documented fallback for old servers, such as one photo plus a simple caption/keyboard or a sequence of plain paragraphs. Preserve critical URLs and handle callback ownership.

```python
# scripts/ on sys.path. Build without network.
from examples import download, post
plan = download(chat_id, file_name, download_url, photo="attach://cover")
method, payload, report = plan
# Only after authorization for this destination and file
# result, status = post(plan, {"cover": trusted_jpeg_path})
```

The optional post helper uses TELEGRAM_BOT_TOKEN from the environment, buffers bodies in memory, and targets the official server. Use your framework's streaming uploader for large files. Keep tokens out of source, chat, screenshots and exception URLs. Check authoritative destinations before using file links. A URL syntax check is not a domain allowlist.

```python
# aiogram version with native Rich support
from aiogram.types import InputRichMessage, InputRichMessageMedia, InputMediaPhoto, FSInputFile
async def show(bot, chat_id, jpeg):
    media = InputRichMessageMedia(id="hero", media=InputMediaPhoto(media=FSInputFile(jpeg)))
    msg = InputRichMessage(html='<h2>جلد فصل</h2><img src="tg://photo?id=hero"/>',
                           media=[media], is_rtl=True)
    return await bot.send_rich_message(chat_id=chat_id, rich_message=msg)
```

```js
// grammY with native Rich support
import { InputFile } from "grammy";
export async function show(bot, chatId, jpeg) {
  return bot.api.sendRichMessage(chatId, {
    is_rtl: true, html: '<h2>جلد فصل</h2><img src="tg://photo?id=hero"/>',
    media: [{id: "hero", media: {type: "photo", media: new InputFile(jpeg)}}]
  });
}
```

For native Bot API blocks, use a string for plain text or an array mixing strings and RichText objects. Example rich_message object for 10.2+ follows.

```json
{"is_rtl":true,"blocks":[{"type":"heading","size":2,"text":"وضعیت فایل"},{"type":"paragraph","text":["فایل ",{"type":"bold","text":"آماده"}," است."]}]}
```

## Updates

- Edit actual rich content with editMessageText plus chat_id, message_id and rich_message, omitting text and parse_mode. Preserve the keyboard intentionally. For inline_message_id edits use existing file IDs. Direct upload and explicit URL uploads are restricted. Use editMessageCaption to change a standard media caption. Do not invent editRichMessage. Avoid redundant edits.
- Stream only in a private chat with sendRichMessageDraft, nonzero stable draft_id per generation, balanced snapshot and optional short user-visible tg-thinking status. Coalesce updates and serialize edits. Use pre-uploaded media for explicit bindings. Respect stopped_message_generation when enabling can_stop. Drafts expire around 30 seconds. Finalize once with sendRichMessage without draft-only tags when generation completes normally. Keep state per chat, thread and job.
- For 429 honor retry_after. For a permanent 400 fix the payload first. A timeout after POST leaves delivery uncertain. Do not immediately send another variant. Never enable paid broadcasting as a formatting fix.

## User session / self-bot

Inspect the actual SDK and protocol layer. A user session cannot use bot tokens or a Bot API method as its own account. Telegram's Rich Text Editor is a Premium user feature. In TDLib the HTML and Markdown rich sources are marked bots only. For an eligible user session use the current TDLib sendMessage with inputMessageRichMessage and richMessageSourceBlocks. Construct input page blocks and richText objects, preserving TDLib type names. Example TDLib JSON input_message_content follows.

```json
{"@type":"inputMessageRichMessage","clear_draft":false,"message":{"@type":"inputRichMessage","is_rtl":true,"detect_automatic_blocks":true,"source":{"@type":"richMessageSourceBlocks","blocks":[{"@type":"inputPageBlockSectionHeading","size":2,"text":{"@type":"richTextPlain","text":"فصل تازه"}},{"@type":"inputPageBlockParagraph","text":{"@type":"richTextBold","text":{"@type":"richTextPlain","text":"ترجمه آماده است"}}}]}}}
```

TDLib also defines inputPageBlockPhoto and richTextCustomEmoji with alternative_text. Use TDLib's own file schema and check destination restrictions. For Telethon, Pyrogram or forks inspect the installed generated types. Never assume their HTML parser recognizes Bot API tags. If native rich types are unavailable, use supported plain formatting entities with UTF-16 ranges and send_file/photo with a caption. For classic custom emoji use the library's native custom emoji entity over the matching emoji. Verify account entitlement and the returned entities.
