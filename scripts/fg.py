#!/usr/bin/env python3
"""feishu-group: query Feishu IM history (recent/from/search/since/message/members)."""
import argparse
import json
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
    PDT = ZoneInfo("America/Los_Angeles")
except Exception:
    PDT = timezone(timedelta(hours=-7))

import os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from _auth import get_tenant_token  # noqa: E402
from _aliases import (  # noqa: E402
    resolve_chat, resolve_sender, lookup_sender_alias, lookup_chat_alias,
    list_chat_aliases, list_sender_aliases,
)

API = "https://open.feishu.cn/open-apis"


def _api_get(path, params=None, token=None):
    url = f"{API}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(
        url, headers={"Authorization": f"Bearer {token}"}, method="GET"
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            return json.loads(body)
        except Exception:
            return {"code": -1, "msg": f"HTTP {e.code}: {body[:300]}"}


def _ts_to_pdt(ts_ms_str):
    try:
        ms = int(ts_ms_str)
        dt = datetime.fromtimestamp(ms / 1000, tz=PDT)
        return dt.strftime("%Y-%m-%d %H:%M:%S PDT")
    except Exception:
        return ts_ms_str


def _extract_text(msg):
    """Extract a short text excerpt from message body.content (JSON string)."""
    try:
        body = msg.get("body", {}) or {}
        content = body.get("content")
        if not content:
            return ""
        try:
            c = json.loads(content)
        except Exception:
            return str(content)[:200]
        mt = msg.get("msg_type", "")
        if mt == "text":
            return c.get("text", "")[:200]
        if mt == "post":
            parts = []
            title = c.get("title")
            if title:
                parts.append(title)
            for line in (c.get("content") or []):
                for seg in line:
                    tag = seg.get("tag")
                    if tag == "text":
                        parts.append(seg.get("text", ""))
                    elif tag == "a":
                        parts.append(seg.get("text", ""))
                    elif tag == "at":
                        parts.append("@" + (seg.get("user_id") or ""))
                    elif tag == "img":
                        parts.append("[img]")
            return " ".join(parts)[:200]
        if mt == "interactive":
            # try header.title.content / config / elements
            hdr = (c.get("header") or {}).get("title", {}).get("content") if isinstance(c.get("header"), dict) else None
            if hdr:
                return f"[card] {hdr}"[:200]
            return "[card]"[:200]
        if mt == "image":
            return "[image]"
        if mt == "file":
            return f"[file] {c.get('file_name', '')}"
        if mt == "audio":
            return "[audio]"
        if mt == "sticker":
            return "[sticker]"
        return str(c)[:200]
    except Exception as e:
        return f"[parse-err: {e}]"


def _sender_id_of(msg):
    s = msg.get("sender") or {}
    return s.get("id"), s.get("id_type")


def _to_brief(msg):
    sid, sid_type = _sender_id_of(msg)
    return {
        "message_id": msg.get("message_id"),
        "create_time": _ts_to_pdt(msg.get("create_time")),
        "sender_id": sid,
        "sender_id_type": sid_type,
        "sender_alias": lookup_sender_alias(sid),
        "msg_type": msg.get("msg_type"),
        "parent_id": msg.get("parent_id"),
        "root_id": msg.get("root_id"),
        "text_excerpt": _extract_text(msg),
    }


def _fetch_page(chat_id, token, page_token=None, page_size=50, sort="ByCreateTimeDesc"):
    params = {
        "container_id_type": "chat",
        "container_id": chat_id,
        "sort_type": sort,
        "page_size": page_size,
    }
    if page_token:
        params["page_token"] = page_token
    return _api_get("/im/v1/messages", params, token=token)


def _emit(items, args):
    if args.pretty:
        for it in items:
            ts = it.get("create_time", "")
            who = it.get("sender_alias") or it.get("sender_id") or "?"
            mt = it.get("msg_type", "")
            mid = it.get("message_id", "")
            print(f"[{ts}] {who} ({mt}) {mid}")
            print(f"    {it.get('text_excerpt','')}")
    else:
        for it in items:
            print(json.dumps(it, ensure_ascii=False))


def cmd_recent(args, token):
    chat = resolve_chat(args.chat)
    resp = _fetch_page(chat, token, page_size=min(args.limit, 50))
    if resp.get("code") != 0:
        print(f"[api error] {resp}", file=sys.stderr)
        return 3
    items = (resp.get("data") or {}).get("items") or []
    items = items[: args.limit]
    if args.full:
        if args.pretty:
            for m in items:
                print(json.dumps(m, ensure_ascii=False, indent=2))
        else:
            for m in items:
                print(json.dumps(m, ensure_ascii=False))
    else:
        _emit([_to_brief(m) for m in items], args)
    return 0 if items else 4


def _scan_messages(chat_id, token, max_n, predicate=None, stop_when=None):
    """Iterate descending pages until max_n collected or stop_when(msg) True."""
    out = []
    page_token = None
    fetched = 0
    while fetched < max_n:
        size = min(50, max_n - fetched)
        resp = _fetch_page(chat_id, token, page_token=page_token, page_size=size)
        if resp.get("code") != 0:
            raise RuntimeError(f"api error: {resp}")
        data = resp.get("data") or {}
        items = data.get("items") or []
        if not items:
            break
        for m in items:
            fetched += 1
            if stop_when and stop_when(m):
                return out, True
            if predicate is None or predicate(m):
                out.append(m)
        if not data.get("has_more"):
            break
        page_token = data.get("page_token")
        if not page_token:
            break
    return out, False


def cmd_from(args, token):
    chat = resolve_chat(args.chat)
    sender = resolve_sender(args.sender)
    is_app = sender.startswith("cli_")
    is_user = sender.startswith("ou_")

    def pred(m):
        sid, st = _sender_id_of(m)
        if is_app:
            return st == "app_id" and sid == sender
        if is_user:
            return st == "open_id" and sid == sender
        return sid == sender

    matched, _ = _scan_messages(chat, token, args.scan, predicate=pred)
    matched = matched[: args.limit]
    if args.full:
        for m in matched:
            print(json.dumps(m, ensure_ascii=False))
    else:
        _emit([_to_brief(m) for m in matched], args)
    return 0 if matched else 4


def cmd_search(args, token):
    chat = resolve_chat(args.chat)
    needle = args.text.lower()

    def pred(m):
        return needle in _extract_text(m).lower()

    matched, _ = _scan_messages(chat, token, args.scan, predicate=pred)
    matched = matched[: args.limit]
    _emit([_to_brief(m) for m in matched], args)
    return 0 if matched else 4


def cmd_since(args, token):
    chat = resolve_chat(args.chat)
    if args.hours:
        cutoff = datetime.now(tz=PDT) - timedelta(hours=args.hours)
    elif args.days:
        cutoff = datetime.now(tz=PDT) - timedelta(days=args.days)
    else:
        cutoff = datetime.now(tz=PDT) - timedelta(hours=2)
    cutoff_ms = int(cutoff.timestamp() * 1000)

    def stop(m):
        try:
            return int(m.get("create_time", 0)) < cutoff_ms
        except Exception:
            return False

    def keep(m):
        try:
            return int(m.get("create_time", 0)) >= cutoff_ms
        except Exception:
            return False

    out, _ = _scan_messages(chat, token, args.scan, predicate=keep, stop_when=stop)
    _emit([_to_brief(m) for m in out], args)
    return 0 if out else 4


def cmd_message(args, token):
    mid = args.message_id
    resp = _api_get(f"/im/v1/messages/{mid}", token=token)
    if resp.get("code") != 0:
        print(f"[api error] {resp}", file=sys.stderr)
        return 3
    items = (resp.get("data") or {}).get("items") or []
    if not items:
        print("[not found]", file=sys.stderr)
        return 4
    msg = items[0]

    if args.full:
        print(json.dumps(msg, ensure_ascii=False, indent=2 if args.pretty else None))
    else:
        b = _to_brief(msg)
        if args.pretty:
            print(json.dumps(b, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(b, ensure_ascii=False))

    if args.reactions:
        rresp = _api_get(
            f"/im/v1/messages/{mid}/reactions",
            params={"page_size": 50},
            token=token,
        )
        print("--- reactions ---")
        print(json.dumps(rresp.get("data", {}), ensure_ascii=False, indent=2 if args.pretty else None))

    if args.replies:
        # Threaded replies: list messages with parent_id
        chat_id = msg.get("chat_id")
        if not chat_id:
            print("[replies: chat_id missing]", file=sys.stderr)
        else:
            scanned, _ = _scan_messages(
                chat_id, token, 200,
                predicate=lambda m: m.get("parent_id") == mid or m.get("root_id") == mid,
            )
            print("--- replies ---")
            for m in scanned:
                if args.full:
                    print(json.dumps(m, ensure_ascii=False))
                else:
                    print(json.dumps(_to_brief(m), ensure_ascii=False))
    return 0


def cmd_members(args, token):
    chat = resolve_chat(args.chat)
    page_token = None
    members = []
    while True:
        params = {"member_id_type": "open_id", "page_size": 100}
        if page_token:
            params["page_token"] = page_token
        resp = _api_get(f"/im/v1/chats/{chat}/members", params=params, token=token)
        if resp.get("code") != 0:
            print(f"[api error] {resp}", file=sys.stderr)
            return 3
        data = resp.get("data") or {}
        items = data.get("items") or []
        members.extend(items)
        if not data.get("has_more"):
            break
        page_token = data.get("page_token")
        if not page_token:
            break

    # Bots: use chat info / bots endpoint isn't standard; rely on members member_id_type
    # The standard members API only returns user members. Bots show via separate endpoint.
    bots = []
    if args.with_bots:
        binfo = _api_get(f"/im/v1/chats/{chat}/bots", token=token)
        if binfo.get("code") == 0:
            bots = (binfo.get("data") or {}).get("items") or []
        # endpoint may not exist; ignore errors silently

    out = {
        "chat_id": chat,
        "chat_alias": lookup_chat_alias(chat),
        "member_count": len(members),
        "members": members,
    }
    if args.with_bots:
        out["bots"] = bots
    print(json.dumps(out, ensure_ascii=False, indent=2 if args.pretty else None))
    return 0


def main():
    p = argparse.ArgumentParser(prog="fg.py", description="Feishu group history query")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_common(sp, need_chat=True):
        if need_chat:
            sp.add_argument("--chat", required=True, help="chat alias or chat_id")
        sp.add_argument("--limit", type=int, default=20)
        sp.add_argument("--scan", type=int, default=200, help="max msgs to scan client-side")
        sp.add_argument("--pretty", action="store_true")
        sp.add_argument("--full", action="store_true")

    sp = sub.add_parser("recent")
    add_common(sp)

    sp = sub.add_parser("from")
    add_common(sp)
    sp.add_argument("--sender", required=True, help="alias / cli_xxx / ou_xxx")

    sp = sub.add_parser("search")
    add_common(sp)
    sp.add_argument("--text", required=True)

    sp = sub.add_parser("since")
    add_common(sp)
    sp.add_argument("--hours", type=float)
    sp.add_argument("--days", type=float)

    sp = sub.add_parser("message")
    sp.add_argument("message_id")
    sp.add_argument("--full", action="store_true")
    sp.add_argument("--pretty", action="store_true")
    sp.add_argument("--replies", action="store_true")
    sp.add_argument("--reactions", action="store_true")

    sp = sub.add_parser("members")
    sp.add_argument("--chat", required=True)
    sp.add_argument("--with-bots", action="store_true")
    sp.add_argument("--pretty", action="store_true")

    sp = sub.add_parser("aliases")
    sp.add_argument("--pretty", action="store_true")

    args = p.parse_args()

    if args.cmd == "aliases":
        out = {"chats": list_chat_aliases(), "senders": list_sender_aliases()}
        print(json.dumps(out, ensure_ascii=False, indent=2 if args.pretty else None))
        return 0

    # validate alias if --chat present and looks unresolved
    if hasattr(args, "chat") and args.chat:
        resolved = resolve_chat(args.chat)
        if not resolved.startswith("oc_"):
            print(
                f"[alias error] '{args.chat}' not a known chat alias and not a chat_id (oc_*).\n"
                f"available: {', '.join(list_chat_aliases())}",
                file=sys.stderr,
            )
            return 2

    try:
        token = get_tenant_token()
    except Exception as e:
        print(f"[auth error] {e}", file=sys.stderr)
        return 3

    handlers = {
        "recent": cmd_recent,
        "from": cmd_from,
        "search": cmd_search,
        "since": cmd_since,
        "message": cmd_message,
        "members": cmd_members,
    }
    return handlers[args.cmd](args, token) or 0


if __name__ == "__main__":
    sys.exit(main())
