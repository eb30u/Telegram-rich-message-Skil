"""Check Rich Markdown media and mixed HTML offline, without rewriting the payload."""
from html import escape
import re

from telegram_html import MEDIA, check, check_id, web


_WARNING = ("Markdown counts are approximate. Check rendering, links and automatic "
            "formatting in the target Telegram client.")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_IMAGE = re.compile(r"""!\[([^\[\]]*)\]\(([^\s()"']+)(?:[ \t]+(?:"([^"]*)"|'([^']*)'))?\)""")
_INLINE = re.compile(r"`+|!\[|</?[a-zA-Z][a-zA-Z0-9-]*(?:\s[^<>]*)?/?>|&(?:[a-z]+|#[0-9]+|#x[\da-fA-F]+);")
_TAGS = {kind: tag for tag, kind in MEDIA.items()}


def _image(token, standalone):
    label, url, double, single = token.groups()
    caption = double or single or ""
    emoji = re.fullmatch(r"tg://emoji\?id=([0-9]+)", url)
    if emoji:
        check_id(emoji[1])
        return f'<tg-emoji emoji-id="{emoji[1]}">{escape(label)}</tg-emoji>'
    time = re.fullmatch(r"tg://time\?unix=([0-9]+)(?:&format=([a-zA-Z]*))?", url)
    if time:
        return f'<tg-time unix="{time[1]}" format="{time[2] or ""}">{escape(label)}</tg-time>'
    if not standalone:
        raise ValueError("put Markdown media on a separate line")
    ref = re.fullmatch(r"tg://(photo|video|audio|document)\?id=[A-Za-z0-9_-]{1,64}", url)
    if ref:
        tag = _TAGS[ref[1]]
    else:
        # Telegram infers remote media types. An img placeholder checks the URL and count.
        try:
            web(url)
        except ValueError:
            raise ValueError("expected HTTP(S) media or a tg:// binding") from None
        tag = "img"
    end = "/>" if tag == "img" else f"></{tag}>"
    block = f'<{tag} src="{escape(url)}"{end}'
    if caption:
        return f"<figure>{block}<figcaption>{escape(caption)}</figcaption></figure>"
    return block


def _line(line):
    """Keep HTML tags outside code spans and escape ordinary comparisons and ampersands."""
    output = []
    pos = 0
    ticks = 0
    stripped = line.strip()
    for match in _INLINE.finditer(line):
        if match.start() < pos:
            continue
        value = match[0]
        if value.startswith("`"):
            if not ticks:
                ticks = len(value)
            elif len(value) == ticks:
                ticks = 0
            continue
        if ticks:
            continue
        output.append(escape(line[pos:match.start()], quote=False))
        if value == "![":
            token = _IMAGE.match(line, match.start())
            if not token:
                raise ValueError("malformed Markdown media marker")
            output.append(_image(token, token[0] == stripped))
            pos = token.end()
        else:
            output.append(value)
            pos = match.end()
    if ticks:
        raise ValueError("close inline code on the same line or use a fenced block")
    output.append(escape(line[pos:], quote=False))
    return "".join(output)


def check_markdown(source, media=(), *, draft=False, reuse_only=False):
    """Project supported markers into the existing HTML checker solely for linting."""
    if not isinstance(source, str) or not source.strip():
        raise ValueError("expected nonempty Markdown")
    rendered = []
    fence = None
    for line in source.split("\n"):
        marker = _FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = None
                rendered.append("</pre>")
            else:
                rendered.append(escape(line, quote=False))
        elif marker:
            fence = marker[1]
            rendered.append("<pre>")
        else:
            rendered.append(_line(line))
    if fence:
        raise ValueError("unclosed Markdown code fence")
    report = check("\n".join(rendered), "draft" if draft else "rich", media, reuse_only=reuse_only)
    report["warnings"] = [_WARNING]
    return report
