# fg.py subcommands — full reference

## recent
拉群最近 N 条消息（倒序）。
```
fg.py recent --chat <alias|chat_id> [--limit 20] [--pretty] [--full]
```

## from
按 sender 过滤。`--sender` 接受 alias / `cli_xxx` (app_id) / `ou_xxx` (open_id)。
```
fg.py from --chat <chat> --sender <s> [--limit 10] [--scan 200] [--pretty] [--full]
```

## search
全文 substring 检索（client-side，case-insensitive）。
```
fg.py search --chat <chat> --text "..." [--limit 50] [--scan 200] [--pretty]
```

## since
时间窗口（PDT 当地）。
```
fg.py since --chat <chat> [--hours N | --days N] [--scan 500] [--pretty]
```

## message
单条详情。
```
fg.py message <om_xxx> [--full] [--replies] [--reactions] [--pretty]
```
- `--replies`：扫所在 chat 最近 200 条找 `parent_id`/`root_id` 匹配
- `--reactions`：调 `/im/v1/messages/:id/reactions`

## members
群成员名册。
```
fg.py members --chat <chat> [--with-bots] [--pretty]
```

## aliases
列出已知 alias。
```
fg.py aliases [--pretty]
```

## 退出码

| code | 含义 |
|------|------|
| 0 | 成功 |
| 2 | alias / chat 错误 |
| 3 | API 失败 |
| 4 | 无结果 |
