# Verification notes

The offline profile targets Bot API 10.5. Check the [Rich limits](https://core.telegram.org/bots/api#rich-message-limits), [map zoom](https://core.telegram.org/bots/api#inputrichblockmap), [table cells](https://core.telegram.org/bots/api#richblocktablecell) and [caption edits](https://core.telegram.org/bots/api#editmessagecaption) when changing those checks. Treat community reports as test cases.

## Primary references

- [Bot API changelog](https://core.telegram.org/bots/api-changelog) and [bot feature guide](https://core.telegram.org/bots/features#messages-and-formatting). Review differences by version, especially expandable quotation blocks changing from text to blocks in 10.5. [Official demo](https://t.me/RichTextDemoBot).
- [Regular HTML](https://core.telegram.org/bots/api#html-style), [entities](https://core.telegram.org/bots/api#messageentity), [photo](https://core.telegram.org/bots/api#sendphoto), [keyboard](https://core.telegram.org/bots/api#inlinekeyboardbutton). Check the owner Premium and Fragment wording before changing the policy.
- [Rich limits and syntax](https://core.telegram.org/bots/api#rich-message-formatting-options), [HTML](https://core.telegram.org/bots/api#rich-html-style), [bindings](https://core.telegram.org/bots/api#inputrichmessagemedia), [buttons](https://core.telegram.org/bots/api#richmessagebutton), [drafts](https://core.telegram.org/bots/api#sendrichmessagedraft), [edits](https://core.telegram.org/bots/api#editmessagetext). The general HTTP(S) media note coexists with explicit tg:// bindings. Match each binding to a nested InputMedia.
- [getCustomEmojiStickers](https://core.telegram.org/bots/api#getcustomemojistickers), [getStickerSet](https://core.telegram.org/bots/api#getstickerset), [user emoji docs](https://core.telegram.org/api/custom-emoji), [Premium editor](https://telegram.org/blog/communities-editor-invisible-messages).

## Code paths to inspect

- [Bot API Client.cpp](https://github.com/tdlib/telegram-bot-api/blob/master/telegram-bot-api/Client.cpp) search get_input_rich_message, process_send_rich_message_query and process_edit_message_text_query. Check the JSON envelope before debugging HTML. [TDLib MessageEntity.cpp](https://github.com/tdlib/td/blob/master/td/telegram/MessageEntity.cpp) parse_html handles classic tags, byte offsets and attributes. [TDLib types](https://github.com/tdlib/td/blob/master/td/generate/scheme/td_api.tl) distinguish richMessageSourceHtml and richMessageSourceBlocks.
- [aiogram method](https://docs.aiogram.dev/en/latest/_modules/aiogram/methods/send_rich_message.html), [grammY signature](https://github.com/grammyjs/grammY/blob/main/src/core/api.ts), [typed TSX builders](https://github.com/grammyjs/format). Check local dependencies before copying examples.
- Compare [community skill](https://github.com/serejaris/telegram-skills/tree/main/skills/tg-rich-messages) for media examples and [converter](https://github.com/kobaltgit/tg-rich-converter) for splitting LLM responses. Verify conversions on Persian fixtures and mixed-direction text.
- [#865](https://github.com/tdlib/telegram-bot-api/issues/865), [#880](https://github.com/tdlib/telegram-bot-api/issues/880), [#904](https://github.com/tdlib/telegram-bot-api/issues/904) describe emoji loss on some rich edits. Check present behavior in the actual chat. Avoid asserting a universal bug or guaranteed fix.

## Regression matrix

| Symptom | First check | Test |
|---|---|---|
| Unsupported start tag | Method vs dialect | Reject p/img in classic, accept dedicated rich blocks |
| Bad entity offset | Encoding and escaping | Persian, ZWNJ, 👍, mixed ASCII filename and URL with & |
| Photo absent | Binding, rights, source and transport | Test file_id, explicit multipart, public direct URL separately |
| Emoji becomes Unicode | Eligibility, valid sticker, response | Direct vs inline, private vs supergroup vs channel, standalone vs reply, initial vs edit |
| Button spins | Handler and callback size | 64 vs 65 bytes, old job ID, unauthorized tap and repeated tap |
| Layout broken | Client support, direction, row widths | Android small screen plus Desktop, light and dark, long names |
| Partial answer only | Draft lifetime and finalization | Concurrent jobs, stop event, timeout, 429, single final send |

For test evidence record the API/SDK versions, method, target type, sanitized payload shape and returned field names. Keep message contents and credentials private.
