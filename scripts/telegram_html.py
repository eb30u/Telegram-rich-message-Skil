"""Offline Telegram HTML preflight and builders. Python 3.10+, standard library.
Deliberately conservative HTML profile. No API credentials, no automatic sending.
"""
import argparse
import collections
from html import escape, unescape
import json
import re
import sys
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from layout import check_map, check_table

def locate(text, offset):
    """Map a zero-based UTF-8 parser offset to one-based line and column."""
    data = text.encode("utf-8")
    require(type(offset) is int and 0 <= offset <= len(data), "byte offset outside UTF-8 input")
    start = offset
    while 0 < start < len(data) and data[start] & 0xC0 == 0x80:
        start -= 1
    prefix = data[:start].decode("utf-8")
    return {"byte_offset": offset, "line": prefix.count("\n") + 1,
            "column": len(prefix.rpartition("\n")[2]) + 1,
            "character_index": len(prefix), "byte_in_character": offset - start}

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def u16(text):
    return len(text.encode("utf-16-le")) // 2

def span(text, start, stop, kind, **extra):
    """Python string indexes into final plain text, half-open."""
    require(0 <= start < stop <= len(text), "invalid range")
    return dict(type=kind, offset=u16(text[:start]), length=u16(text[start:stop]), **extra)

def eligible(chat_type, *, direct=True, owner_premium=False, fragment=False):
    return fragment is True or (owner_premium is True and direct is True and
                                chat_type in ("private", "group", "supergroup"))

def check_id(value):
    require(isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,18}",value)
            and int(value) < 2**63, "use the decimal custom_emoji_id as a string")

def alternative(s):
    # Shape check only. Compare with Sticker.emoji in production.
    atom = r"(?:[0-9#*]\ufe0f?\u20e3|[\U0001f1e6-\U0001f1ff]{2}|[\u00a9\u00ae\u203c-\u3299\U0001f000-\U0001faff]\ufe0f?[\U0001f3fb-\U0001f3ff]?)"
    require(isinstance(s,str) and re.fullmatch(atom+r"(?:\u200d"+atom+r")*", s),
            "supply one matching Unicode emoji from Sticker.emoji")

def emoji(alt, emoji_id=None, allowed=False):
    alternative(alt)
    if not emoji_id or allowed is not True:
        return escape(alt)
    check_id(emoji_id)
    return f'<tg-emoji emoji-id="{emoji_id}">{escape(alt)}</tg-emoji>'

def ids(obj):
    """Nested rich text, classic entities, or buttons. Exclude quoted content."""
    if isinstance(obj, list):
        for item in obj:
            yield from ids(item)
    elif isinstance(obj, dict):
        for k,v in obj.items():
            if k in ("custom_emoji_id", "icon_custom_emoji_id") and isinstance(v,str):
                yield v
            elif k not in ("reply_to_message","external_reply","quote","pinned_message"):
                yield from ids(v)

def inspect_result(result, expected):
    if not isinstance(result,dict):
        return {"state":"unverified"}
    seen = collections.Counter(ids({k:result.get(k) for k in
        ("entities","caption_entities","rich_message","reply_markup")}))
    missing = collections.Counter(expected) - seen
    return {"state":"missing" if missing else "matched","missing":dict(missing)}

def web(url):
    require(isinstance(url,str), "expected URL string")
    p=urlsplit(url)
    require(p.scheme in ("http","https") and p.hostname and p.username is None and
            not re.search(r"[\s\\\x00-\x1F\x7F]",url), "expected absolute HTTP(S) URL without credentials")
    _ = p.port
    return url

def file_reference(ref, *, reuse_only=False):
    """Return the required multipart part, if any. Never open a local path."""
    require(isinstance(ref, str) and ref, "missing file reference")
    if reuse_only:
        require("://" not in ref, "use a previous file_id in drafts")
    if ref.startswith("attach://"):
        require(re.fullmatch("attach://[A-Za-z0-9_-]+", ref), "bad multipart name")
        return ref[9:]
    if "://" in ref:
        web(ref)
    else:
        require(re.fullmatch("[A-Za-z0-9_-]+", ref), "expected file_id, HTTP(S), or attach://part")

LIMITS = {"caption": 1024, "classic": 4096, "rich": 32768, "draft": 32768}
VOID = {"img", "br", "hr", "input", "tg-map"}

class LimitExceeded(ValueError):
    """A complete message is too large, even if its markup is valid."""


COMMON=set("b strong i em u ins s strike del code pre tg-spoiler a tg-time tg-emoji blockquote".split())
BLOCK=set("h1 h2 h3 h4 h5 h6 p footer hr ul ol aside table details tg-math-block tg-button-row tg-collage tg-slideshow figure pre blockquote tg-thinking".split())
MEDIA={"img":"photo","video":"video","audio":"audio","tg-document":"document"}
RICH=COMMON | BLOCK | set(MEDIA) | set("mark sub sup tg-reference tg-math li input br cite figcaption tr td th caption summary tg-button tg-map".split())
ATTR={
 "a":"href name","tg-reference":"name","tg-emoji":"emoji-id","tg-time":"unix format","code":"class",
 "span":"class","blockquote":"expandable","details":"open","ol":"start reversed type",
 "li":"value type","input":"type checked","table":"bordered striped compact",
 "td":"colspan rowspan align valign","th":"colspan rowspan align valign","img":"src tg-spoiler alt",
 "tg-map":"lat long zoom",
 "video":"src tg-spoiler","audio":"src","tg-document":"src","tg-button-row":"align",
 "tg-button":"type style url data text"
}
FLAGS=set("expandable open checked reversed bordered striped compact tg-spoiler".split())
TAG=re.compile(r"""<([a-z][a-z0-9-]*)((?:\s+[a-z-]+(?:=(?:"[^"<>]*"|'[^'<>]*'))?)*)\s*(/?)>""")
ATTR_TOKEN=re.compile(r"""(\s+)([a-z-]+)(=("[^"]*"|'[^']*'))?""")

def parse(s,rich):
    names="lt gt amp quot"+(" apos nbsp hellip mdash ndash lsquo rsquo ldquo rdquo" if rich else "")
    require(isinstance(s,str) and not re.search(r"<[!?]|\x00",s), "invalid markup, comments and declarations unsupported")
    require(not re.search(r"&(?!(?:#(?:[0-9]+|x[0-9a-fA-F]+)|"+"|".join(names.split())+r");)",s),
            "unescaped & or unsupported named entity")
    def tag(m):
        t,attrs,closed=m.groups()
        def attr(a):
            gap,key,value,_=a.groups()
            require(value or key in FLAGS, f"quote attribute {key}")
            return gap+key+(value or '=""')
        attrs=ATTR_TOKEN.sub(attr,attrs)
        if t in VOID:
            closed="/"
        else:
            require(not closed, f"use an explicit closing tag for {t}")
        return f"<{t}{attrs}{closed}>"
    rest=re.sub(r"</[a-z][a-z0-9-]*>", "",TAG.sub("",s))
    require("<" not in rest and ">" not in rest,"malformed tag or raw angle bracket")
    xml=TAG.sub(tag,s)
    for name in names.split()[4:]:
        xml=xml.replace("&"+name+";","&#"+str(ord(unescape("&"+name+";")))+";")
    try:
        return ET.fromstring("<root>"+xml+"</root>")
    except ET.ParseError as exc:
        raise ValueError(f"unbalanced or invalid HTML ({exc})") from None

def check(source, mode="rich", media=()):
    require(mode in ("classic","caption","rich","draft"),"invalid mode")
    rich=mode in ("rich","draft")
    require(isinstance(media, (list, tuple)), "expected an array of media bindings")
    require(rich or not media,"media bindings require rich HTML")
    root=parse(source,rich)
    bound,used,parts,custom={},{},set(),[]
    anchors,links=set(),set()
    text_len=blocks=attachments=depth=0
    for b in media:
        require(isinstance(b, dict) and isinstance(b.get("media"), dict), "expected {id, media: {type, media}}")
        key,m=b.get("id"),b["media"]
        require(isinstance(key,str) and re.fullmatch("[A-Za-z0-9_-]{1,64}",key) and key not in bound,"bad or duplicate media id")
        require(isinstance(m.get("type"), str), "missing media type")
        part = file_reference(m.get("media"), reuse_only=mode=="draft")
        if part:
            parts.add(part)
        bound[key]=m["type"]

    def visit(e, ancestors):
        nonlocal text_len,blocks,attachments,depth
        t,a=e.tag,e.attrib
        parent=ancestors[-1] if ancestors else None
        kids=[k.tag for k in e]
        content=(e.text or "")+"".join(k.tail or "" for k in e)
        require(len(ancestors)<= (16 if rich else 64),"nesting too deep")
        depth=max(depth,len(ancestors))
        text_len+=len(content)
        if parent:
            require(t in (RICH if rich else COMMON|{"span"}), f"<{t}> outside {mode} profile")
            require(set(a)<=set(ATTR.get(t,"").split()),f"unsupported attribute on <{t}>")
            require(t!="tg-thinking" or mode=="draft","tg-thinking is draft only")
            if rich and t in BLOCK|{"li","tr"}:
                blocks+=1
            if rich and t in BLOCK:
                require(parent in ("root","li","details","blockquote"),f"misplaced block {t}")
            if t in ("blockquote","a","tg-button"):
                require(t not in ancestors,"illegal nesting "+t)
            if parent in ("code","tg-emoji","tg-math","tg-math-block") or (parent=="pre" and t!="code"):
                raise ValueError("escape source code and keep emoji fallback plain")
            if not rich and t in ("pre","code"):
                require(parent=="root" or (t=="code" and parent=="pre"),"do not mix code with formatting")
            if not rich and t in ("a","tg-time","tg-emoji","blockquote"):
                require(not set(ancestors)&{"a","tg-time","tg-emoji","blockquote"},"overlapping entities")
            if t=="code" and a:
                require(parent=="pre" and re.fullmatch(r"language-[A-Za-z0-9_+#.-]+",a['class']),"use pre/code for language")
            if t=="span":
                require(a.get("class")=="tg-spoiler","use tg-spoiler")
            if t=="tg-time":
                require(re.fullmatch("[0-9]+",a.get("unix","")) and re.fullmatch("r|w?[dD]?[tT]?",a.get("format","")),"bad tg-time")
            if t=="tg-emoji":
                check_id(a.get("emoji-id"))
                alternative(content)
                custom.append(a["emoji-id"])
            if t in ("a","tg-reference"):
                if "name" in a:
                    require(rich and a["name"] and len(a)==1 and a["name"] not in anchors,"bad anchor")
                    anchors.add(a["name"])
                else:
                    url=a.get("href","")
                    require(t=="a" and url,"missing href/name")
                    if url.startswith("#") and rich:
                        links.add(url[1:])
                    elif not (re.fullmatch(r"tg://user\?id=[0-9]+",url) or
                              (rich and re.fullmatch(r"(mailto|tel):\S+",url))):
                        web(url)
            if t=="tg-map":
                require(parent in ("root","li","details","figure","blockquote"), "put maps in a separate block")
                check_map(a)
                attachments+=1
                blocks+=1
            if t in MEDIA:
                src=a.get("src","")
                if t=="img" and src.startswith("tg://emoji?id="):
                    require(parent not in ("figure","tg-collage","tg-slideshow"), "use a photo block here")
                    check_id(src[14:])
                    alternative(a.get("alt",""))
                    custom.append(src[14:])
                    text_len+=len(a["alt"])
                else:
                    require(parent in ("root","li","details","tg-collage","tg-slideshow","figure","blockquote"),"put media in a separate block")
                    require(not kids and not content.strip(),"media goes in src")
                    attachments+=1
                    blocks+=1
                    if src.startswith("tg://"):
                        prefix="tg://"+MEDIA[t]+"?id="
                        key=src[len(prefix):]
                        require(src.startswith(prefix) and key in bound,"missing or mismatched media binding")
                        require(bound[key] in {"video":{"video","animation"},"audio":{"audio","voice_note"}}.get(MEDIA[t],{MEDIA[t]}),"wrong media type")
                        used[key]=True
                    else:
                        require(mode!="draft","use a bound file_id for draft media")
                        web(src)
            if t in ("table","tr","ul","ol","tg-button-row","figure","tg-collage","tg-slideshow"):
                allowed={"table":{"tr","caption"},"tr":{"td","th"},"ul":{"li"},"ol":{"li"},
                  "tg-button-row":{"tg-button"},"figure":set(MEDIA)|{"figcaption","tg-map"},
                  "tg-collage":{"img","video","figcaption"},"tg-slideshow":{"img","video","figcaption"}}[t]
                require(kids and set(kids)<=allowed and not content.strip(),f"invalid children of {t}")
            if t=="figure":
                require(kids[0]!="figcaption" and kids[1:] in ([],["figcaption"]),"bad figure")
            if t in ("tg-slideshow","tg-collage"):
                require(kids[0]!="figcaption" and "figcaption" not in kids[:-1], "put one optional caption after gallery media")
            if t=="details":
                require(kids[:1]==["summary"] and kids.count("summary")==1,"use one leading summary")
            if t=="table":
                check_table(e)
            parents={"summary":["details"],"li":["ul","ol"],"input":["li"],"caption":["table"],"tr":["table"],
                     "td":["tr"],"th":["tr"],"figcaption":["figure","tg-collage","tg-slideshow"],"cite":["figcaption","blockquote","aside"]}
            require(t not in parents or parent in parents[t],"invalid parent for "+t)
            if t=="input":
                require(a.get("type")=="checkbox","only list checkboxes")
            if t=="tg-button-row":
                require(a.get("align","center") in ("left","center","right"),"bad alignment")
            if t=="tg-button":
                kind=a.get("type")
                attr={"callback_data":"data","url":"url","copy_text":"text","web_app":"url","disabled":None}
                require(kind in attr and set(a)-{"type","style"}==({attr[kind]} if attr[kind] else set()),"bad or unsupported button action")
                require(set(kids)<={"tg-time","tg-emoji"} and "".join(e.itertext()).strip(),"invalid button label")
                require(a.get("style","") in ("","primary","danger","success") or (a["style"]=="link" and kind=="callback_data"),"bad button style")
                if "url" in a:
                    web(a["url"])
                    require(kind!="web_app" or a["url"].startswith("https://"),"Mini App requires HTTPS")
                if "data" in a:
                    require(1<=len(a["data"].encode())<=64,"callback must be 1–64 UTF-8 bytes")
                if "text" in a:
                    require(1<=len(a["text"])<=256,"copy text must be 1–256 characters")
        for child in e:
            visit(child,ancestors+[t])
    visit(root,[])
    require(links<=anchors,"unresolved anchor")
    require(set(used)==set(bound),"unused media binding")
    require(mode=="caption" or "".join(root.itertext()).strip() or attachments or custom,"empty message")
    for label, count, maximum in (("text",text_len,LIMITS[mode]),("blocks",blocks,500),("media",attachments,50)):
        if count > maximum:
            raise LimitExceeded(f"{mode} {label} limit exceeded ({count}/{maximum})")
    return dict(characters=text_len,blocks_estimate=blocks,depth=depth,media=attachments,
                multipart=sorted(parts),custom_emoji_ids=custom)

def build(mode, chat_id, source, media=(), photo=None, draft_id=None, *,
          is_rtl=True, skip_entity_detection=False, reply_markup=None, message_id=None):
    """Build one direct-chat send, draft or edit without contacting Telegram."""
    require(type(is_rtl) is bool and type(skip_entity_detection) is bool, "expected boolean options")
    require(mode in ("rich","draft") or (is_rtl and not skip_entity_detection),
            "direction and entity detection apply only to Rich HTML")
    require(mode=="draft" or draft_id is None, "draft_id requires draft mode")
    require(mode=="caption" or photo is None, "photo requires caption mode")
    if message_id is not None:
        require(mode!="draft" and type(message_id) is int and message_id>0,
                "edits need a positive message_id and cannot be drafts")
        require(photo is None, "caption edits cannot replace the photo")
    media=deepcopy(media)
    report=check(source,mode,media)
    payload={"chat_id":chat_id}
    if reply_markup is not None:
        from inline_keyboard import validate_keyboard
        require(mode!="draft", "drafts do not take reply_markup")
        report["custom_emoji_ids"].extend(validate_keyboard(reply_markup))
        payload["reply_markup"]=deepcopy(reply_markup)
    if mode in ("rich","draft"):
        msg={"html":source,"is_rtl":is_rtl}
        if skip_entity_detection:
            msg["skip_entity_detection"]=True
        if media:
            msg["media"]=list(media)
        method="sendRichMessage"
        payload["rich_message"]=msg
        if mode=="draft":
            require(type(chat_id) is int and chat_id>0, "drafts require a private chat ID")
            require(type(draft_id) is int and draft_id,"nonzero draft_id required")
            payload["draft_id"]=draft_id
            method+="Draft"
    else:
        payload["parse_mode"]="HTML"
        if mode=="classic":
            method="sendMessage"
            payload["text"]=source
        else:
            method="sendPhoto"
            payload["caption"]=source
            if message_id is None:
                require(photo,"photo required")
                part=file_reference(photo)
                if part:
                    report["multipart"].append(part)
                payload["photo"]=photo
    if message_id is not None:
        payload["message_id"]=message_id
        method="editMessageCaption" if mode=="caption" else "editMessageText"
    require(not set(report["multipart"]).intersection(payload), "upload part conflicts with parameter")
    return method,payload,report

def read_input(path):
    """Read UTF-8 (including Windows BOM) consistently in both CLIs."""
    if path=="-":
        return sys.stdin.buffer.read().decode("utf-8-sig")
    return Path(path).read_bytes().decode("utf-8-sig")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=[*LIMITS, "locate"])
    p.add_argument("file",nargs="?",default="-",help="HTML file, default stdin")
    p.add_argument("--media",help="file with JSON array of bindings")
    p.add_argument("--byte-offset", type=int, help="zero-based UTF-8 offset for locate")
    args=p.parse_args()
    try:
        src=read_input(args.file)
        if args.mode=="locate":
            require(args.byte_offset is not None and not args.media, "locate requires --byte-offset and no media")
            print(json.dumps(locate(src, args.byte_offset)))
            sys.exit(0)
        require(args.byte_offset is None, "--byte-offset requires locate mode")
        bindings=json.loads(read_input(args.media)) if args.media else []
        print(json.dumps(check(src,args.mode,bindings),ensure_ascii=False))
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as exc:
        sys.exit("Check failed: "+str(exc))
