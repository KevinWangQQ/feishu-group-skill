---
name: feishu-group
description: Query Feishu (Lark) group chat history — recent N / by sender / full-text search / time window / single message detail / member roster. Solves the lag and truncation problem of cached group memory by going straight to the Feishu Open API. Use when the agent is asked "what did X say recently / did anyone mention Y / show me the full card / who's in this group / what was discussed in the last N hours".
---

# feishu-group

OpenClaw skill that wraps the Feishu Open Platform IM API behind a single Python entrypoint (`fg.py`) so an agent can answer group-history questions in **one line** instead of grepping a stale local cache.

## When to use

Trigger phrases (any language pattern matching these intents):
- "最近 N 条" / "刚才发了啥" / "last N messages"
- "X 说了啥" / "X 最近发" / "X 提到过 Y 吗" / "what did X say"
- "群里讨论过 / 提到过 X 吗" / "did anyone mention X"
- "那条消息完整内容" / "full card content" / "expand that quote"
- "群成员都是谁" / "who is in this group"
- "过去 N 小时/今天/昨天 群里聊了啥" / "what was discussed in the last N hours"

**When not to use**: sending messages or adding reactions → use the OpenClaw `message` tool. Reading your own past replies → use `sessions_history`.

## Commands

```
fg.py recent  --chat <alias|chat_id> [--limit 20]
fg.py from    --chat <alias|chat_id> --sender <alias|cli_xxx|ou_xxx> [--limit 10] [--scan 200]
fg.py search  --chat <alias|chat_id> --text "..." [--limit 50] [--scan 200]
fg.py since   --chat <alias|chat_id> (--hours N | --days N) [--limit 200]
fg.py message <om_xxx> [--full] [--replies] [--reactions]
fg.py members --chat <alias|chat_id> [--with-bots]
fg.py aliases
```

Common flags: `--pretty` (human-readable), `--full` (raw Feishu JSON incl. card schema), `--scan N` (client-side filter scan depth, default 200).

## Aliases

Edit `scripts/_aliases.py` to add shortcuts for chats and bots:

```python
CHATS = {
    "team-dev": "oc_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
    "my-dm":    "oc_yyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyy",
}
SENDERS = {
    "mybot": "cli_xxxxxxxxxxxxxxxx",
}
```

`--chat` / `--sender` accept either an alias or a raw id. Human users: pass `ou_xxx` open_id directly.

## Output

**Default** (one JSON per line, compact):
```json
{"message_id":"om_...","create_time":"2026-05-04 16:48:49 PDT","sender_id":"cli_...","sender_alias":"mybot","msg_type":"post","text_excerpt":"...up to 200 chars...","parent_id":null,"root_id":null}
```

**`--pretty`**: `[time] alias (msg_type) message_id` + indented body excerpt.

**`--full`**: raw Feishu JSON (full `body.content`, card schema, sender fields).

Exit codes: `0` ok · `2` alias error · `3` API error · `4` no results.

## Setup

1. Create or reuse a Feishu custom app with IM read scopes:
   - `im:message:readonly_app` (or `im:message`)
   - `im:chat:readonly` (or `im:chat`)
2. Configure credentials. The bundled `_auth.py` reads from `~/.openclaw/openclaw.json` at:
   - `channels.feishu.accounts.default.appId` / `appSecret` (preferred)
   - or `channels.feishu.appId` / `appSecret` (fallback)
   
   Or override via env: `FEISHU_APP_ID` / `FEISHU_APP_SECRET`.
3. Add chat/sender aliases to `scripts/_aliases.py`.
4. Smoke test:
   ```
   python3 scripts/fg.py aliases
   python3 scripts/fg.py recent --chat <your-alias> --limit 3 --pretty
   ```

## Why

Most agent frameworks cache group chat history as flat text files refreshed on a cron (15min – 4h). That's fine for archival recall, but breaks for "what did X just say" / "expand the card I'm replying to" / "who's in this group". This skill goes straight to the source.

## References

- `references/subcommands.md` — full parameter spec per command
- `references/api-mapping.md` — subcommand → Feishu Open API endpoint cross-reference

## Known limitations (v0)

- Cross-chat semantic search not yet implemented.
- `members --with-bots` depends on `chats/:id/bots` endpoint stability — graceful fallback when unavailable.
- Card excerpt only takes `header.title`; complex element trees require `--full`.

## License

MIT
