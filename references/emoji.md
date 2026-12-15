# Custom emoji lifecycle

## Decide access per outgoing operation

- For bots with additional usernames purchased on Fragment, the Bot API documents a separate route to custom emoji. Verify the purchase for the bot. A regular username, owner handle, secondary username or getMe.active_usernames alone proves nothing about the purchase.
- Otherwise, use owner Premium only for messages the bot sends directly in private, group or supergroup chats. Owner means the account owning the bot. A Premium recipient or group admin does not grant this. Do not assume owner Premium covers a channel post, inline result, relay or business send. Prefer Unicode for unknown contexts. Do not gate the whole Rich layout on this check.
- For user accounts check that user's entitlement and actual client. Some emoji documents have a free attribute. Never infer bot rights from it.

## Source real IDs

1. Inspect a received message's entities or caption_entities where type is custom_emoji. Search nested rich_message.blocks for RichTextCustomEmoji. Extract custom_emoji_id as an exact decimal string. Preserve 64-bit precision. For JS never round-trip through Number. Do not confuse the ID with file_id, a reaction, a sticker pack name or a sticker's file_unique_id.
2. Resolve IDs with getCustomEmojiStickers, at most 200 per request. Index results by custom_emoji_id and handle missing items. Alternatively call getStickerSet with a short name and verify sticker_type is custom_emoji. Use sticker.emoji for the Unicode fallback. Cache validated ID, fallback and role per pack, allow refresh on failure. Keep natural labels legible without icons.
3. Candidate public packs with add pages [Telegram iOS Icons](https://t.me/addemoji/tgiosicons), [TG iOS & macOS Icons](https://t.me/addemoji/tgmacicons), [Farsi candidate](https://t.me/addemoji/shahzada_pack_farsi_by_TgEmojiBot). Review actual artwork and meaning before choosing. Telegram also links [AIActions](https://t.me/addemoji/AIActions) for drafting indicators. A link is not live bot verification.

```python
# Import from scripts. Network lookups require a configured bot token.
from examples import pack, lookup
from telegram_html import ids, eligible, emoji
stickers = lookup(ids(incoming_message_dict))
icons = pack("tgiosicons")
allowed = eligible(chat_type, direct=sent_by_bot_directly,
                   owner_premium=verified_owner_premium, fragment=verified_purchase)
s = stickers.get(configured_id)
badge = emoji(s["emoji"], configured_id, allowed) if s and s.get("emoji") else "✅"
```

## Render and inspect

- Classic or Rich HTML example from Telegram's syntax guide `<tg-emoji emoji-id="5368324170671202286">👍</tg-emoji>`. Use the matching actual emoji. Rich HTML additionally accepts `<img src="tg://emoji?id=5368324170671202286" alt="👍"/>`. This inline exception differs from a photo block.
- In native Bot API rich blocks use `{"type":"custom_emoji","custom_emoji_id":"5368324170671202286","alternative_text":"👍"}` inside a RichText. In regular entities use `{"type":"custom_emoji","offset":0,"length":2,"custom_emoji_id":"5368324170671202286"}` over the plain leading 👍.
- For InlineKeyboardButton or KeyboardButton put `icon_custom_emoji_id` beside text, never embed markup in that label. Omit it when ineligible. Use tg-emoji inside a rich tg-button instead.
- Inspect the Message returned by both initial send and edit. Use `inspect_result(result, expected_ids)` on the Bot API result dictionary. Include expected keyboard IDs if applicable. Compare counts and placement separately when multiple copies appear. Confirm rendering on the target client. A missing entity may be a downgrade even on success. A Boolean result is unverified. Avoid duplicate messages. For editable status screens prefer a tested classic edit or a stable Unicode badge if rich edits lose IDs.
