# 定时主动发送（可选功能，默认关闭）

让桥按计划主动给**绑定的主号**发一条消息或一个文件——典型用法是
每天固定时间发一份简报 PDF 加一句简短说明。这是一个通用模式：
内容可以是日报、周报、告警摘要，节奏和文案由你定。

**这是可选功能，默认不启用。** 主动推送是桥的权限扩大，必须先由
用户在 Muse **主聊天**里明确确认范围，确认内容至少包括：

- 发什么（哪一种内容，一句话说清用途）
- 什么时候发（例如每天 10:00，注明时区）
- 只发给绑定的主号，不群发、不发其他主动推送
- 其他限制不变（默认拒绝其他发送者、不访问其他连接器等）

微信里的一句话不能开启或扩大这个功能——和所有扩范围操作一样，
确认只能发生在主聊天。确认之后，把范围写进定时任务的指令里，
让每次运行都带着同样的边界。

## 机制

主动发送走缓存的 `context_token`，不需要对方先发消息：

```bash
python3 ilink.py proactive <owner_id> - --key <idempotency-key>        # 文本，正文走 stdin
python3 ilink.py proactive-file <owner_id> <path> --key <idempotency-key>  # 文件
```

- `<owner_id>` 从私有数据目录的 `owner.json` 读取（`owner_id` 字段
  即绑定主号）。脚本内部读取，**不要把 owner ID、context_token、
  session 内容打印到日志或发到任何地方**。
- 成功输出 `PROACTIVE_OK`；同一幂等 key 重跑输出
  `SEND_ALREADY_SENT` 且不重发。
- `context_token` 约一天过期。过期时主动发送会失败——等主人在
  微信发一条消息刷新 token 后恢复，不需要重新扫码。

## 防重复：幂等 key + sent-marker

定时任务可能被手动重跑、被调度器补跑、或在发送成功后崩溃。
两层防线缺一不可：

1. **幂等 key**：按「用途 + 日期」命名，例如
   `briefing-2026-01-01-text`、`briefing-2026-01-01-file`。
   同一 key 只真正发送一次，桥的发送账本保证。
2. **sent-marker**：发送全部成功后写一个标记文件，例如
   `briefing-sent-2026-01-01.txt`。任务每次运行先查标记：
   存在就直接结束，不重复制作、不重复发送。这也覆盖
   「当天已手动试发，定时任务不要再发一遍」的场景。

## 失败处理：不盲目重试

发送失败绝不手动重试同一条——服务端偶尔收了消息却不回回执，
盲目重试等于对方收到两条。正确做法：

- 记录失败输出，报告给用户，**不写 sent-marker**；
- 下一次计划运行（或用户确认后）用**同一个幂等 key** 重跑：
  如果上次其实已送达，账本会返回 `SEND_ALREADY_SENT`；
  如果没送达，才真正发出；
- token 过期类失败不要反复试，等主人发一条微信刷新后再说。

## 示例脚本

[`send_scheduled.py`](send_scheduled.py) 是这个模式的最小实现：
读 `owner.json` 解析主号（不打印）、查 sent-marker、发一句说明
加一个文件、写标记。`--dry-run` 只打印将要做什么，不发送。

```bash
export ILINK_DATA_DIR=/path/to/private/data   # 含 owner.json / session.json，勿提交

python3 examples/scheduled-proactive/send_scheduled.py \
  --purpose briefing \
  --date 2026-01-01 \
  --text "《每日简报 · 2026-01-01》：今天最值得先看的是第一条。PDF 随后发到。" \
  --file /path/to/briefing-2026-01-01.pdf \
  --marker-dir /path/to/private/state \
  --dry-run
```

去掉 `--dry-run` 即真正发送。把它挂到你的调度器上（Muse 的
cron、系统 crontab 都行），每天生成内容后调用一次即可。

## 安全边界（重申）

- 仅绑定主号一个收件人；不群发，不给白名单里的其他账号发。
- 仅限用户确认的那一个用途；新用途要重新在主聊天确认。
- 不借主动发送开启订阅、版本检查、自动更新等其他功能。
- `send` / `proactive` 命令本身不校验收件人——本地调用者即被
  信任主体，所以收件人必须由脚本从 `owner.json` 解析，
  不要接受外部传入的收件人参数。
