"""Chat & sender alias tables for feishu-group skill.

Edit this file to add your own Feishu chat_id and bot app_id shortcuts.
The skill will accept either an alias defined here or a raw chat_id / cli_id.
"""

# Map short alias -> chat_id (oc_*)
# Example:
#   "team-dev": "oc_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
CHATS = {
    # "your-group-alias": "oc_REPLACE_WITH_YOUR_CHAT_ID",
}

# Map short alias -> bot app_id (cli_*)
# Example:
#   "mybot": "cli_xxxxxxxxxxxxxxxx",
SENDERS = {
    # "your-bot-alias": "cli_REPLACE_WITH_YOUR_APP_ID",
}

_REV_CHATS = {v: k for k, v in CHATS.items()}
_REV_SENDERS = {v: k for k, v in SENDERS.items()}


def resolve_chat(s: str) -> str:
    if not s:
        return s
    return CHATS.get(s, s)


def resolve_sender(s: str) -> str:
    if not s:
        return s
    return SENDERS.get(s, s)


def lookup_chat_alias(chat_id: str):
    return _REV_CHATS.get(chat_id)


def lookup_sender_alias(sender_id: str):
    return _REV_SENDERS.get(sender_id)


def list_chat_aliases():
    return sorted(CHATS.keys())


def list_sender_aliases():
    return sorted(SENDERS.keys())
