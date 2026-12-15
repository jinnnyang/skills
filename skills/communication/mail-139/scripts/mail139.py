#!/usr/bin/env python3
"""Minimal IMAP/SMTP client for 139 mailbox (China Mobile).

Why not himalaya: 139's IMAP endpoint presents an old TLS setup (SHA-1
certificate / weak DH group). rustls-based clients abort the handshake;
Python's ssl works with SECLEVEL=1.

Config: C:/Users/jinnn/.secrets/mail139.json
{
  "email": "jinnyang@139.com",
  "auth_code": "...",
  "imap_host": "imap.139.com", "imap_port": 993,
  "smtp_host": "smtp.139.com", "smtp_port": 465
}

Usage:
  mail139.py check
  mail139.py folders [--json]
  mail139.py list [--folder INBOX] [--limit 20] [--unread] [--json]
  mail139.py search [--from X] [--subject X] [--since YYYY-MM-DD] [--before YYYY-MM-DD] [--json]
  mail139.py read --uid 123 [--folder INBOX] [--html] [--save-attachments DIR] [--json]
  mail139.py send --to A --subject S --text T [--html H] [--attach FILE]... [--no-save-sent]
"""
import argparse
import base64
import email
import imaplib
import json
import mimetypes
import os
import re
import smtplib
import ssl
import sys
import time
from email.header import decode_header
from email.message import EmailMessage
from email.parser import BytesHeaderParser
from email.utils import formatdate, make_msgid
from html.parser import HTMLParser

DEFAULT_CONFIG = os.path.join(os.path.expanduser("~"), ".secrets", "mail139.json")


def load_config(path=None):
    p = path or os.environ.get("MAIL139_CONFIG") or DEFAULT_CONFIG
    with open(p, encoding="utf-8-sig") as f:
        cfg = json.load(f)
    cfg["auth_code"] = (cfg.get("auth_code") or "").strip()
    if not cfg.get("email") or not cfg.get("auth_code"):
        raise SystemExit(f"config incomplete (need email + auth_code): {p}")
    return cfg


def ssl_context():
    ctx = ssl.create_default_context()
    # 139 needs legacy DH / SHA-1 signature tolerance.
    ctx.set_ciphers("DEFAULT:@SECLEVEL=1")
    return ctx


def imap_conn(cfg):
    m = imaplib.IMAP4_SSL(
        cfg.get("imap_host", "imap.139.com"),
        int(cfg.get("imap_port", 993)),
        ssl_context=ssl_context(),
    )
    m._encoding = "utf-8"  # 139 accepts UTF-8 literals in SEARCH without CHARSET
    m.login(cfg["email"], cfg["auth_code"])
    return m


def smtp_conn(cfg):
    s = smtplib.SMTP_SSL(
        cfg.get("smtp_host", "smtp.139.com"),
        int(cfg.get("smtp_port", 465)),
        context=ssl.create_default_context(),
        timeout=30,
    )
    s.login(cfg["email"], cfg["auth_code"])
    return s


def decode_mutf7(s):
    """Decode IMAP modified UTF-7 folder names to str."""
    out = []
    i = 0
    while i < len(s):
        ch = s[i]
        if ch != "&":
            out.append(ch)
            i += 1
            continue
        j = s.find("-", i)
        if j == -1:
            out.append(s[i:])
            break
        chunk = s[i + 1:j]
        if chunk == "":
            out.append("&")
        else:
            b64 = chunk.replace(",", "/")
            b64 += "=" * (-len(b64) % 4)
            try:
                out.append(base64.b64decode(b64).decode("utf-16-be", "replace"))
            except Exception:
                out.append(s[i:j + 1])
        i = j + 1
    return "".join(out)


def encode_mutf7(s):
    """Encode a folder name to IMAP modified UTF-7 (RFC 3501)."""
    out = []
    buf = []

    def flush():
        if not buf:
            return
        b = "".join(buf).encode("utf-16-be")
        b64 = base64.b64encode(b).decode("ascii").rstrip("=").replace("/", ",")
        out.append("&" + b64 + "-")
        buf.clear()

    for ch in s:
        if 0x20 <= ord(ch) <= 0x7E:
            flush()
            out.append("&-" if ch == "&" else ch)
        else:
            buf.append(ch)
    flush()
    return "".join(out)


def folder_list(m):
    typ, data = m.list()
    if typ != "OK":
        raise SystemExit(f"LIST failed: {data}")
    folders = []
    for raw in data:
        if not raw:
            continue
        line = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
        mt = re.match(r'^\((?P<flags>[^)]*)\)\s+(?P<delim>NIL|"[^"]*")\s+(?P<name>.*)$', line)
        if not mt:
            continue
        name = mt.group("name").strip()
        if name.startswith('"') and name.endswith('"'):
            name = name[1:-1]
        folders.append({
            "name": decode_mutf7(name),
            "raw": name,
            "flags": mt.group("flags").split(),
        })
    return folders


def decode_hdr(value):
    if not value:
        return ""
    try:
        parts = decode_header(value)
        out = []
        for text, charset in parts:
            if isinstance(text, bytes):
                out.append(text.decode(charset or "utf-8", "replace"))
            else:
                out.append(text)
        return "".join(out)
    except Exception:
        return value


def header_summary(raw_header, uid, flags=None, size=None):
    msg = BytesHeaderParser().parsebytes(raw_header)
    return {
        "uid": uid.decode() if isinstance(uid, bytes) else str(uid),
        "from": decode_hdr(msg.get("From")),
        "to": decode_hdr(msg.get("To")),
        "cc": decode_hdr(msg.get("Cc")),
        "subject": decode_hdr(msg.get("Subject")),
        "date": decode_hdr(msg.get("Date")),
        "message_id": (msg.get("Message-ID") or "").strip(),
        "flags": flags or [],
        "size": size,
    }


def _decode_part(part):
    payload = part.get_payload(decode=True)
    if payload is None:
        return ""
    charset = part.get_content_charset() or "utf-8"
    try:
        return payload.decode(charset, "replace")
    except LookupError:
        return payload.decode("utf-8", "replace")


class _TextHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag in ("p", "div", "br", "li", "tr"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def html_to_text(html):
    p = _TextHTML()
    p.feed(html)
    text = "".join(p.parts)
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def body_parts(msg):
    text, html, attachments = [], [], []
    for part in msg.walk():
        ctype = part.get_content_type()
        disp = (part.get("Content-Disposition") or "").lower()
        filename = part.get_filename()
        if filename and "attachment" in disp or filename and ctype not in ("text/plain", "text/html"):
            attachments.append({
                "filename": decode_hdr(filename) or "attachment",
                "content_type": ctype,
                "size": len(part.get_payload(decode=True) or b""),
                "part": part,
            })
            continue
        if ctype == "text/plain":
            text.append(_decode_part(part))
        elif ctype == "text/html":
            html.append(_decode_part(part))
    return text, html, attachments


def cmd_check(cfg, args):
    m = imap_conn(cfg)
    folders = folder_list(m)
    m.logout()
    s = smtp_conn(cfg)
    s.quit()
    print(f"IMAP+SMTP login OK for {cfg['email']}")
    for f in folders:
        print(" ", f["name"])


def cmd_folders(cfg, args):
    m = imap_conn(cfg)
    folders = folder_list(m)
    m.logout()
    if args.json:
        print(json.dumps(folders, ensure_ascii=False, indent=2))
    else:
        for f in folders:
            print(f["name"])


def _search_uids(m, criteria):
    typ, data = m.uid("search", None, criteria)
    if typ != "OK":
        raise SystemExit(f"SEARCH failed: {data}")
    return data[0].split() if data and data[0] else []


def _list_block(m, uids, folder, limit):
    rows = []
    for uid in uids[-limit:][::-1]:
        typ, data = m.uid("fetch", uid, "(FLAGS RFC822.SIZE BODY.PEEK[HEADER])")
        if typ != "OK" or not data or not isinstance(data[0], tuple):
            continue
        meta, raw = data[0][0].decode("utf-8", "replace"), data[0][1]
        flags = re.findall(r"\\[A-Za-z]+", meta)
        size = re.search(r"RFC822\.SIZE (\d+)", meta)
        row = header_summary(raw, uid, flags, int(size.group(1)) if size else None)
        row["folder"] = folder
        rows.append(row)
    return rows


def cmd_list(cfg, args):
    m = imap_conn(cfg)
    m.select(encode_mutf7(args.folder), readonly=True)
    criteria = "UNSEEN" if args.unread else "ALL"
    uids = _search_uids(m, criteria)
    rows = _list_block(m, uids, args.folder, args.limit)
    m.logout()
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    for r in rows:
        flag = "*" if "\\Seen" not in r["flags"] else " "
        print(f"{flag} {r['uid']:>6}  {r['date'][:31]:31}  {r['from'][:40]:40}  {r['subject']}")


def _imap_date(s):
    # YYYY-MM-DD -> 01-Jan-2026
    import datetime
    d = datetime.date.fromisoformat(s)
    return d.strftime("%d-%b-%Y")


def cmd_search(cfg, args):
    parts = []
    if args.from_: parts.append(f'FROM "{args.from_}"')
    if args.subject: parts.append(f'SUBJECT "{args.subject}"')
    if args.text: parts.append(f'TEXT "{args.text}"')
    if args.since: parts.append(f"SINCE {_imap_date(args.since)}")
    if args.before: parts.append(f"BEFORE {_imap_date(args.before)}")
    criteria = " ".join(parts) or "ALL"
    m = imap_conn(cfg)
    m.select(encode_mutf7(args.folder), readonly=True)
    uids = _search_uids(m, criteria)
    rows = _list_block(m, uids, args.folder, args.limit)
    m.logout()
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    print(f"{len(uids)} match(es), showing {len(rows)}")
    for r in rows:
        print(f"{r['uid']:>6}  {r['date'][:31]:31}  {r['from'][:40]:40}  {r['subject']}")


def cmd_read(cfg, args):
    m = imap_conn(cfg)
    m.select(encode_mutf7(args.folder), readonly=True)
    typ, data = m.uid("fetch", args.uid, "(FLAGS BODY.PEEK[])")
    if typ != "OK" or not data or not isinstance(data[0], tuple):
        raise SystemExit(f"UID {args.uid} not found in {args.folder}")
    meta, raw = data[0][0].decode("utf-8", "replace"), data[0][1]
    flags = re.findall(r"\\[A-Za-z]+", meta)
    msg = email.message_from_bytes(raw)
    text, html, attachments = body_parts(msg)
    saved = []
    if args.save_attachments:
        os.makedirs(args.save_attachments, exist_ok=True)
        for a in attachments:
            safe = re.sub(r'[\\/:*?"<>|]', "_", a["filename"])
            p = os.path.join(args.save_attachments, safe)
            with open(p, "wb") as f:
                f.write(a["part"].get_payload(decode=True) or b"")
            saved.append(p)
    body = "\n".join(t for t in text if t.strip()) or html_to_text("\n".join(html))
    result = header_summary(raw, args.uid, flags)
    result.update({
        "folder": args.folder,
        "body": body,
        "attachments": [{k: a[k] for k in ("filename", "content_type", "size")} for a in attachments],
        "saved_attachments": saved,
    })
    if args.html:
        result["html"] = "\n".join(html)
    m.logout()
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    print(f"From: {result['from']}\nTo: {result['to']}\nDate: {result['date']}\nSubject: {result['subject']}")
    if attachments:
        print("Attachments: " + ", ".join(f"{a['filename']} ({a['size']}B)" for a in attachments))
    print("-" * 60)
    print(body)


def _sent_folders(m):
    """Return raw IMAP names for sent-like folders, preferred first."""
    folders = folder_list(m)
    prefer = ["Sent", "Sent Messages", "已发送", "已发送邮件"]
    def score(f):
        if f["name"] in prefer:
            return prefer.index(f["name"])
        if re.search(r"sent|发送", f["name"], re.I):
            return len(prefer)
        return 999
    return [f["raw"] for f in sorted(folders, key=score) if score(f) < 999]


def cmd_send(cfg, args):
    msg = EmailMessage()
    msg["From"] = args.from_ or cfg["email"]
    msg["To"] = ", ".join(args.to)
    if args.cc:
        msg["Cc"] = ", ".join(args.cc)
    msg["Subject"] = args.subject
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid()
    if args.text:
        msg.set_content(args.text)
        if args.html:
            msg.add_alternative(args.html, subtype="html")
    elif args.html:
        msg.set_content(html_to_text(args.html))
        msg.add_alternative(args.html, subtype="html")
    else:
        raise SystemExit("need --text or --html")
    for path in args.attach or []:
        ctype, _ = mimetypes.guess_type(path)
        maintype, subtype = (ctype or "application/octet-stream").split("/", 1)
        with open(path, "rb") as f:
            msg.add_attachment(f.read(), maintype=maintype, subtype=subtype,
                               filename=os.path.basename(path))
    s = smtp_conn(cfg)
    s.send_message(msg)
    s.quit()
    saved_to = None
    if not args.no_save_sent:
        m = imap_conn(cfg)
        try:
            for raw in _sent_folders(m)[:1]:
                # 139 folder names are non-ASCII; APPEND needs modified UTF-7
                # (already in raw) and an explicitly quoted mailbox.
                try:
                    typ, _ = m.append('"' + raw + '"', "\\Seen",
                                      imaplib.Time2Internaldate(time.time()), msg.as_bytes())
                except Exception:
                    typ = "NO"
                if typ == "OK":
                    saved_to = decode_mutf7(raw)
                    break
        finally:
            m.logout()
    out = {"sent": True, "to": args.to, "subject": args.subject, "saved_to": saved_to}
    print(json.dumps(out, ensure_ascii=False, indent=2))


def build_parser():
    p = argparse.ArgumentParser(description="139 mailbox IMAP/SMTP client")
    p.add_argument("--config", help="config json path")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check", help="verify IMAP and SMTP login")

    sp = sub.add_parser("folders", help="list folders")
    sp.add_argument("--json", action="store_true", help="json output")
    sp.set_defaults(func=cmd_folders)

    sp = sub.add_parser("list", help="list recent messages")
    sp.add_argument("--folder", default="INBOX")
    sp.add_argument("--limit", type=int, default=20)
    sp.add_argument("--unread", action="store_true")
    sp.add_argument("--json", action="store_true", help="json output")
    sp.set_defaults(func=cmd_list)

    sp = sub.add_parser("search", help="search messages")
    sp.add_argument("--folder", default="INBOX")
    sp.add_argument("--from", dest="from_")
    sp.add_argument("--subject")
    sp.add_argument("--text")
    sp.add_argument("--since")
    sp.add_argument("--before")
    sp.add_argument("--limit", type=int, default=20)
    sp.add_argument("--json", action="store_true", help="json output")
    sp.set_defaults(func=cmd_search)

    sp = sub.add_parser("read", help="read one message by UID")
    sp.add_argument("--uid", required=True)
    sp.add_argument("--folder", default="INBOX")
    sp.add_argument("--html", action="store_true", help="also print raw html")
    sp.add_argument("--save-attachments", metavar="DIR")
    sp.add_argument("--json", action="store_true", help="json output")
    sp.set_defaults(func=cmd_read)

    sp = sub.add_parser("send", help="send a message")
    sp.add_argument("--to", action="append", required=True)
    sp.add_argument("--cc", action="append")
    sp.add_argument("--from", dest="from_")
    sp.add_argument("--subject", required=True)
    sp.add_argument("--text")
    sp.add_argument("--html")
    sp.add_argument("--attach", action="append", metavar="FILE")
    sp.add_argument("--no-save-sent", action="store_true")
    sp.set_defaults(func=cmd_send)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    cfg = load_config(args.config)
    if args.cmd == "check":
        cmd_check(cfg, args)
    else:
        args.func(cfg, args)


if __name__ == "__main__":
    main()
