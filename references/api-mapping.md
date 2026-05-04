# subcommand → 飞书 API 端点速查

| subcommand | 端点 | 方法 | 主要参数 |
|------------|------|------|----------|
| `recent` / `from` / `search` / `since` | `/im/v1/messages` | GET | `container_id_type=chat`, `container_id`, `sort_type=ByCreateTimeDesc`, `page_size`, `page_token` |
| `message` | `/im/v1/messages/:message_id` | GET | — |
| `message --reactions` | `/im/v1/messages/:message_id/reactions` | GET | `page_size` |
| `message --replies` | `/im/v1/messages` | GET | 同 recent，client-side 按 `parent_id`/`root_id` 过滤 |
| `members` | `/im/v1/chats/:chat_id/members` | GET | `member_id_type=open_id`, `page_size=100`, `page_token` |
| `members --with-bots` | `/im/v1/chats/:chat_id/bots` | GET | （端点不稳定，容错处理） |
| auth | `/auth/v3/tenant_access_token/internal` | POST | `{app_id, app_secret}` |

## sender 字段说明

`im/v1/messages` 返回里 `sender.id_type`：
- `app_id`：bot（`cli_xxx`）
- `open_id`：人类用户（`ou_xxx`）

`fg.py from --sender` 自动按前缀分流：
- `cli_*` → 比对 `sender.id_type == "app_id"` 且 id 相等
- `ou_*` → 比对 `sender.id_type == "open_id"` 且 id 相等
- alias → 先在 `SENDERS` 表里反查，再走上述规则

## 时间字段

`create_time` 是毫秒字符串。`fg.py` 转 PDT 显示。

## 富文本解析（msg_type=post）

`body.content` 是 JSON 字符串，结构：
```json
{"title":"...","content":[[{"tag":"text|a|at|img","text":"...","href":"...","user_id":"..."}]]}
```
`fg.py` 拼接 text/a/at 段，img 转 `[img]`。
