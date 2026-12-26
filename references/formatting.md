# Telegram HTML and media

## Regular text and captions

Use `sendMessage` with `{"chat_id":123,"text":"<b>دریافت شد</b>\nفایل در صف است.","parse_mode":"HTML"}`. Substitute the approved chat. Text 1–4096 characters after parsing. A conventional `sendPhoto` takes `photo` and optionally `caption` up to 1024 parsed characters, `parse_mode`, `has_spoiler`, `show_caption_above_media` and a keyboard. A photo is at most 10 MB, width plus height at most 10000 and aspect ratio at most 20. For photo albums use sendMediaGroup with 2–10 compatible items and each caption on its InputMedia. Keep controls on an appropriate separate message if needed.

- Use real newlines, b/strong, i/em, s/strike/del, u/ins, tg-spoiler or span class="tg-spoiler", a href, tg-emoji, tg-time, pre, code, blockquote and blockquote expandable. Avoid br, p, img, lists, headings and CSS here.
- Use `&amp; &lt; &gt; &quot;` and numeric entities. Escape dynamic content including filenames and code. Do not escape the whole template. Encode query parameters first, then HTML-escape the URL attribute. Use raw URLs for JSON URL fields.
- Keep entity ranges disjoint or completely nested. Never nest quotes, overlap links, or mix code with emphasis. For syntax highlighting use `<pre><code class="language-python">x &lt; y</code></pre>`. Use `<tg-time unix="1647531900" format="r">زمان رویداد</tg-time>` with Unix seconds, format `r` or `w?[dD]?[tT]?`.
- With explicit entities use final plain text without tags, omit parse_mode including SDK defaults. Count UTF-16 code units in offset and length. Use `span(text, start, stop, kind, **extra)` with Python indexes. On JS strings use UTF-16 indexes directly. Do not split grapheme clusters. For parser errors identifying a byte offset examine UTF-8 bytes of the original HTML.

## Native Rich HTML

Pass inside rich_message.html. Set is_rtl inside rich_message. Use `skip_entity_detection: true` when automatic links, mentions, numbers etc. are undesirable. The HTML parser accepts a documented subset. CSS, browser layouts, JS and generic div/span are not the layout system. The Rich named entities also include apos, nbsp, hellip, mdash, ndash, lsquo, rsquo, ldquo and rdquo. Prefer explicit blocks over source newlines.

```html
<h2>گزارش ترجمه</h2>
<p>فصل هفت آماده است. <mark>نسخهٔ بازبینی‌شده</mark></p>
<table striped compact><tr><th>زبان</th><th>وضعیت</th></tr><tr><td>فارسی</td><td>آماده</td></tr></table>
<details><summary>تغییرات</summary><ul><li>نام‌ها یکدست شد.</li><li>فاصله‌ها اصلاح شد.</li></ul></details>
<tg-button-row align="center"><tg-button type="callback_data" data="book:7:open" style="primary">مشاهدهٔ فصل</tg-button></tg-button-row>
```

- Structure with h1–h6, p, br, footer, hr, ul/ol and li. A checkbox input in a list represents state. For an action use a button. Use table/tr/th/td, caption, bordered/striped/compact. Keep mobile tables narrow. Use details with summary, optional open, blockquote expandable, aside with cite.
- Format inline with the common styles, tg-spoiler, mark, sub, sup, tg-math and tg-time. Use tg-math-block for display LaTeX. Escape backslashes during JSON serialization only as required. Link `<a href="#note">یادداشت</a>` to `<tg-reference name="note">متن</tg-reference>` or to an empty named anchor. Do not output private reasoning in drafts or final messages.
- For media, place a figure between paragraphs. Public HTTP(S) sources go directly in src. Use stable public links with the right MIME, no auth or redirects where possible. For a previous file_id from this bot or a new upload use the binding below. A file_unique_id is not reusable. Put caption in figcaption, credit in cite. Spoil photos/videos with tg-spoiler attribute. Use tg-collage or tg-slideshow for grouped photos/videos.
- Match img/photo, video/video or animation, audio/audio or voice_note, tg-document/document. Keys use 1–64 ASCII letters, digits, underscore or hyphen. The key in the HTML, multipart part name and Telegram file_id serve different purposes.

```json
{"chat_id":123,"rich_message":{"is_rtl":true,"html":"<h2>پیش‌نمایش</h2><figure><img src=\"tg://photo?id=hero\"/><figcaption>جلد کتاب</figcaption></figure><p>نسخهٔ نهایی</p>","media":[{"id":"hero","media":{"type":"photo","media":"attach://cover"}}]}}
```

Send that example as multipart/form-data with chat_id, JSON-encoded rich_message and binary part `cover`. For JSON-only transport replace `attach://cover` with the real file_id. Check media permissions. Only select trusted local paths explicitly. Never turn arbitrary message text into a file path.

## Buttons and limits

Use `<tg-button type="url" url="https://example.org" style="primary">مشاهده</tg-button>` within p or tg-button-row. For callback_data set data to 1–64 UTF-8 bytes. Route to an existing handler, re-check the actor's access, answerCallbackQuery promptly and handle stale taps. For copy_text supply text of 1–256 characters. Rich style link only applies to callback buttons. Other styles are primary, success and danger. The label accepts text, tg-emoji and tg-time. For web_app use HTTPS in a private user-bot chat, check business restrictions. For login_url and switch_inline_query variants consult the current spec.

Prefer one clear button over competing actions. Put a destructive action behind confirmation. An ordinary keyboard uses reply_markup.inline_keyboard with plain labels and exactly one action per button. An example is `{"inline_keyboard":[[{"text":"دریافت","style":"primary","callback_data":"file:7"}]]}`.

Rich limits are 32768 text characters including emoji alternatives and formula source, 500 blocks including nested blocks, list items and rows, 16 levels, 50 media and 20 table columns. Split by complete sections while building, preserve headings/links and repeat table headers where appropriate. Rebind only used media per request. Never slice raw tags. For large code, attach a document.

## Maps and merged cells

Use a dedicated map block or place it first inside a figure with an optional caption. Check longitude and latitude separately. Verify that sharing the location is appropriate.

```html
<figure><tg-map lat="35.7" long="51.4" zoom="11"/><figcaption>تهران</figcaption></figure>
<table compact><caption>گزارش روزانه</caption>
<tr><th rowspan="2" valign="middle">فصل ۷</th><td>ترجمه</td><td>کامل</td></tr>
<tr><td colspan="2" align="center">بازبینی در جریان است</td></tr>
</table>
```

Zoom is optional and ranges from 0 to 24. Each rowspan reserves its columns in later rows. A colspan must fit the available space without crossing a reserved column. A table caption comes before the rows.

The checker uses lowercase tags, quoted attributes, explicit closing tags except for void elements and self-closing video, and no comments. It estimates depth and block count using the HTML tree and counts maps toward the media budget conservatively. Keep margin when close to limits. The planner checks all nine Rich button action shapes. Uncommon emoji sequences and advanced URL schemes can require direct schema checks. See [offline recipes](offline.md) for the supported keyboard subset, splitting and byte offsets.
