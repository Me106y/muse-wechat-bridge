# muse-wechat-bridge

[![CI](https://github.com/Me106y/muse-wechat-bridge/actions/workflows/ci.yml/badge.svg)](https://github.com/Me106y/muse-wechat-bridge/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Me106y/muse-wechat-bridge)](https://github.com/Me106y/muse-wechat-bridge/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)

[中文](README.md) | [English](README.en.md) | [日本語](README.ja.md)

**Bring Muse into WeChat — and create, switch, and continue Muse
side chats right from WeChat.**

QR-code authorization over Tencent's official iLink / ClawBot protocol.
No reverse engineering, no personal account hanging off a hook.
When you're out, you don't switch back to the app: message Muse in
WeChat, get the reply in WeChat; open a side chat per topic so
contexts never bleed into each other.

This is not a bare LLM bot, and not a remote control for a coding CLI.
It connects **Muse itself** — the personal assistant with long-term
memory, goals, and reminders. So the project is polished around the
pitfalls of running a real assistant on WeChat: merging burst messages,
never sending twice, expiring tokens that nag only once, queues that
never silently lose a message, and managing multiple conversations
from inside WeChat.

## Why this one

| Capability | What it means |
|---|---|
| **Manage side chats from WeChat** | `新建旁聊〈name〉` / `切换到〈name〉` / `当前旁聊` / `回到微信私聊`; ordinary messages continue the selected side chat |
| **Verified reply return** | Every routed task carries a correlation_id; only that turn's actual reply from the target side chat comes back — never an old or manually-typed reply. Idempotent, no duplicates |
| **Hard safety boundary** | Only private messages the owner initiates are handled; everyone else is default-denied. Widening the scope requires confirmation in the main Muse chat — a WeChat message cannot expand its own permissions |
| **Official protocol, QR login** | Tencent iLink channel; no personal-account automation, no reverse-engineering ban risk |
| **One-sentence deploy** | Send the repo link to your Muse; it deploys itself per [`AGENTS.md`](AGENTS.md), you just scan once |
| **Opt-in extras, off by default** | Read-only access to a Mac file you explicitly name, scheduled proactive sends (e.g. a daily briefing PDF) — each needs your explicit authorization |

## Quick deploy (recommended)

Send this to your Muse:

```
Connect WeChat to yourself with muse-wechat-bridge: https://github.com/Me106y/muse-wechat-bridge
```

It will deploy following [`AGENTS.md`](AGENTS.md) in the repo root;
you only scan a QR code once. After login it will ask you to **send
the bot a first message within 10 minutes** to bind you as Owner
(the first sender wins — only open that window while you're present).
Afterwards, messages from anyone not on the allowlist are ignored;
their ID is only recorded as pending approval, and approval can only
happen in the main Muse chat — that's the lock that stops a stranger
from talking their way onto the allowlist.

## Using it in WeChat

Once bound, just chat with Muse in WeChat. With side-chat routing
enabled (see
[`examples/muse-hook/SIDECHAT_ROUTING.md`](examples/muse-hook/SIDECHAT_ROUTING.md)),
the bound primary account also gets four session commands:

| Command | Behavior |
|---|---|
| `新建旁聊〈name〉` | Create a fresh Muse side chat and select it; one confirmation back to WeChat |
| `切换到〈name〉` | Switch to an existing side chat (numbered choice on duplicate names); ordinary messages then continue it |
| `当前旁聊` | Reply with the currently selected side chat |
| `回到微信私聊` | Return to the fixed entry chat; later messages are answered there directly |

Replies to ordinary messages come back labelled `【旁聊：name】`.
Selection is stored by stable chat_id; each task's target is fixed at
dispatch time, so switching mid-task never reroutes a running task.
Duplicate WeChat deliveries, timeouts, and worker restarts never run
a task twice or return a stale reply.

## Opt-in extras (off by default)

Both of these stay **off** until you explicitly confirm the scope in
your main Muse chat. A message arriving over WeChat can never widen
its own permissions.

- **Read-only Mac file access**: once authorized, only when the bound
  primary account explicitly names a file/directory in that same
  WeChat message may the target side chat read that location and
  return the result. No modification, no deletion, no expansion to
  Gmail, contacts, or other connectors. This is a prompt-level
  restriction, not a hard sandbox.
- **Scheduled proactive sends**: e.g. proactively sending a daily
  10:00 《每日产品快讯》 (daily product briefing) PDF plus one short
  note to the bound primary account. Only the one purpose you
  confirmed, only to the bound account, never mass messaging;
  idempotency keys plus a sent-marker prevent duplicates, and
  failures are reported, not blindly retried. See the generic
  pattern in
  [`examples/scheduled-proactive/`](examples/scheduled-proactive/README.md).

## Core features

- **Real-time long polling** — the server holds the connection up to
  35s and returns the moment a message lands; backoff reconnects.
- **Burst merging** — before sending, re-check for newer messages and
  merge them into one reply against the newest context instead of
  answering message-by-message like a machine.
- **Image / file / video, both ways** — encrypted CDN upload/download
  with HTTP Range resume; works for replies and proactive sends.
  ECB is a protocol requirement: transport encryption only, no
  integrity — don't send sensitive files expecting protection.
- **"Typing…" indicator** — lit while the reply is being composed.
- **No duplicate sends, deduped inbound** — idempotency keys plus a
  send ledger; inbound filtered by message_id.
- **Owner allowlist, enforced in code** — only accounts in
  `owner.json` can wake the assistant; others are dropped at poll
  time, never queued, never waking anyone. No allowlist configured
  means default-deny everyone.
- **Quoted-message restore** — quote a message in WeChat and the
  assistant sees the original (local id→text cache).
- **Alert loop + health check** — token expiry, poll failures, and
  stuck queues alert once and report recovery; `ilink.py health`
  shows everything with a monitor-friendly exit code.
- **Markdown rendering** — outbound text renders as Markdown in the
  WeChat client (headings, bold, code blocks, tables, links verified;
  task lists, image syntax, and formulas don't render — use
  `send-image` for pictures).
- **Update reminders (opt-in)** — subscribe and new releases are
  announced in WeChat; reply `安装更新` to install in the background
  (verify everything, then replace, roll back on failure, state files
  untouched). Not subscribed means no version checks at all.

## Architecture

```
WeChat ──> iLink server ──getupdates long poll──> ilink.py poll
                                                      │ batch to disk
                                                      ▼
                                              pending queue ──> Muse / worker
                                                      │ merge bursts, compose
                                                      ▼
                                              ilink.py send ──> WeChat
Side-chat routing: WeChat command ──> sidechat_route.py registers
  ──> entry chat dispatches ──> target side chat replies
  ──correlation-verified──> WeChat
Proactive: scheduler ──> ilink.py proactive[-file] (cached context_token) ──> WeChat
```

The core client `ilink.py` depends on no framework — take it alone
and it's a minimal iLink client. Two polling drivers:

| Driver | Best for | Entry |
|---|---|---|
| Muse hook (production) | Muse runtime | `examples/muse-hook/` |
| Standalone daemon (example) | Any server / VPS / Docker | `daemon.py` |
| Hybrid (daemon + hook) | Environments where hook scheduling is throttled | `ilink.py daemon` + `examples/muse-hook/` |

Only one driver may run; a shared driver lock (`ilink-driver.lock`)
enforces it — first one wins, the other quietly yields. Hybrid is the
exception: the daemon polls and persists, the hook only wakes workers,
alerts, and self-checks. Maintenance runs through a single dispatcher
cron (`ilink-dispatch`, every 2 minutes); don't create a pile of
separate jobs for a new deployment. Details in
[`examples/muse-hook/README.md`](examples/muse-hook/README.md) and
[`AGENTS.md`](AGENTS.md).

## Manual quick start

Prefer to run it yourself:

```bash
pip install -r requirements.txt

# 1. QR login (prints a QR image path; scan it with WeChat)
python3 ilink.py qrcode
python3 ilink.py login <qrcode-id>     # session saved to data/session.json

# 2. Bind the owner (required): open the 10-minute window, then send the bot any message
python3 ilink.py bind

# 3. Start long polling (--echo is a demo handler that parrots you back)
python3 daemon.py --echo
```

For LLM replies (any OpenAI-compatible API), use `--llm` mode with
`LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL`. Or self-host
`daemon.py` with Docker on your own VPS/NAS
(`docker compose up -d`; session state lives in the `./data` volume).

Command cheat sheet:

```bash
python3 ilink.py health                                # status self-check
python3 ilink.py poll                                  # one poll round (JSON)
python3 ilink.py send <user_id> <context_token> -      # reply (text via stdin)
python3 ilink.py proactive <user_id> -                 # proactive text (stdin)
python3 ilink.py proactive-file <user_id> <path>       # proactive file
python3 ilink.py send-image <user_id> <ctx> <path>     # reply with an image
python3 ilink.py version-check [--notify]              # check latest release
python3 ilink.py subscribe <owner_id>                  # enable update reminders
python3 ilink.py update-to <tag> [--hook-dir <dir>]    # install a release (rolls back)
python3 ilink.py smoke-test [--no-send]                # end-to-end smoke test
```

The data directory defaults to `./data/` (override with
`ILINK_DATA_DIR`) and must live somewhere that survives restarts:
the send ledger, audit log, pending queue, and contacts cache live
there, and losing them loses dedupe history.

## Security notes

- `data/session.json` is a **login credential**, equivalent to a
  password: keep it local, it's in `.gitignore`, never commit or
  share it. Same for owner IDs, context tokens, and QR material —
  never output or upload them.
- **Default deny**: no `owner.json` means everyone is refused;
  non-allowlisted messages are never queued, never wake the
  assistant, and their media is never downloaded — only a pending ID
  is recorded for your manual approval.
- **Scope changes go through the main chat**: approving new senders,
  security approvals, and enabling opt-in extras (Mac read-only,
  scheduled proactive sends, update subscription) all require
  confirmation in the main Muse chat. A WeChat conversation cannot
  grant itself more access.
- **send/proactive don't check the recipient**: the local CLI caller
  is the trusted party (it holds the shell and the session). Don't
  expose these commands to non-local callers.
- The bot only receives messages **sent to the bot**. It cannot see
  your main account's chats, contacts, or Moments — the official
  protocol has no such endpoints.

## Known limitations (the fine print, up front)

- **No outbound voice messages**: the bot can receive voice (with
  transcription), but the iLink channel silently drops voice the bot
  sends, so `send-voice` / `proactive-voice` are disabled rather
  than fake-succeeding. Send audio as a file instead.
- **No tool-call progress, no outbound quotes**: the channel doesn't
  implement these message types (verified: the server doesn't create
  or render them); this project doesn't fake them.
- **Session lifetime is unpredictable**: when it expires you re-scan
  (the bridge nags about it exactly once).
- **Proactive sends depend on a cached context_token** that expires
  in about a day; after that, the owner sending one WeChat message
  refreshes it and proactive sends work again. No re-scan needed.
- **Updates: code auto-upgrades, the contract (AGENTS.md) doesn't**:
  a new AGENTS.md is downloaded to `AGENTS.md.new` for manual sync.
  Only release tags install, never arbitrary links; the trust anchor
  is the GitHub account's security (hash and code ship in the same
  release; no signature).

## Looking for first real users

This runs daily on the author's own Muse + WeChat; all four side-chat
commands, Mac read-only access, and scheduled briefing delivery have
been verified end-to-end over WeChat. Now it needs a few Muse users
to deploy it for real. Especially wanted: where deployment got stuck,
whether side-chat switching latency is acceptable, and what you'd most
want to ask Muse from WeChat. Feedback via
[Issues](https://github.com/Me106y/muse-wechat-bridge/issues) — every
one gets a reply.

## Acknowledgments

Maintained and evolved by Me106y, derived from the MIT-licensed
[gfydfhcf/wechat-ilink-muse-bridge](https://github.com/gfydfhcf/wechat-ilink-muse-bridge)
with the original copyright and license preserved; see
[`NOTICE.md`](NOTICE.md) and [`LICENSE`](LICENSE). The protocol comes
from Tencent's official iLink ecosystem. This is not an official
Tencent or Meta product.

## License

MIT
