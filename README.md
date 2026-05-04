# feishu-group

> An OpenClaw skill that wraps the Feishu (Lark) Open Platform IM API into one-line subcommands so an LLM agent can answer "what did X just say in the group" / "show me the full card" / "who's in this chat" without grepping a stale cache.

## Quick example

```bash
# Latest 5 messages in a group
python3 scripts/fg.py recent --chat my-team --limit 5 --pretty

# Last 3 messages from a specific bot
python3 scripts/fg.py from --chat my-team --sender mybot --limit 3 --pretty

# Find every message that mentions "deploy"
python3 scripts/fg.py search --chat my-team --text "deploy"

# Full card content + replies of one message
python3 scripts/fg.py message om_xxxxxxxxxxxxx --full --replies

# Group roster
python3 scripts/fg.py members --chat my-team
```

## Commands (v0)

| command | what |
|---------|------|
| `recent` | last N messages in a chat |
| `from` | filter by sender (bot `cli_*` or user `ou_*`) |
| `search` | client-side full-text grep over recent N |
| `since` | time window (`--hours N` / `--days N`) |
| `message` | single message detail (`--full --replies --reactions`) |
| `members` | group roster (`--with-bots`) |
| `aliases` | list configured chat / sender shortcuts |

## Install

1. Drop the repo (or symlink) into your OpenClaw skills directory:
   ```
   ~/.openclaw/workspace/skills/feishu-group/
   ```
2. Configure your Feishu app credentials in `~/.openclaw/openclaw.json` under `channels.feishu.accounts.default` (or set `FEISHU_APP_ID` / `FEISHU_APP_SECRET` env vars).
3. Edit `scripts/_aliases.py` to add chat/bot shortcuts.
4. Required app scopes: `im:message:readonly_app`, `im:chat:readonly` (or the writable equivalents).

See `SKILL.md` for the full agent-facing spec and `references/` for parameter details and API mapping.

## Why

Most agent frameworks cache group history as flat files refreshed on a cron. That's fine for archival recall but useless for "what did X say 30 seconds ago" or "expand the card I just got pinged on". This skill routes those queries straight through the Feishu API.

Built as a sibling skill to OpenClaw's bundled `message` tool — the two compose: this reads, that writes.

## License

MIT
