<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/logo-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/readme/logo-light.svg">
    <img alt="muse-wechat-bridge" src="docs/readme/logo-light.svg" width="520">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/Me106y/muse-wechat-bridge/releases"><img alt="Release" src="https://img.shields.io/github/v/release/Me106y/muse-wechat-bridge?color=22c55e"></a>
  <a href="https://github.com/Me106y/muse-wechat-bridge/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/Me106y/muse-wechat-bridge/actions/workflows/ci.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-yellow.svg"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-blue.svg">
  <a href="https://github.com/Me106y/muse-wechat-bridge/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/Me106y/muse-wechat-bridge?style=social"></a>
</p>

<p align="center"><strong>Bring Muse into WeChat — and create, switch, and continue Muse side chats from inside WeChat.</strong></p>
<p align="center">Official iLink QR login · no reverse engineering · no personal-account automation · one assistant, many conversations</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> ·
  <a href="#using-it-in-wechat">Usage</a> ·
  <a href="#how-it-works">How It Works</a> ·
  <a href="#security-boundaries">Security</a> ·
  <a href="#docs">Docs</a> ·
  <a href="https://github.com/Me106y/muse-wechat-bridge/issues">Issues</a> ·
  <a href="README.md">中文</a> ·
  <a href="README.ja.md">日本語</a>
</p>

<p align="center">
  <img alt="WeChat messages routed through muse-wechat-bridge into Muse side chats" src="docs/readme/hero.svg" width="920">
</p>

---

When you're out, WeChat is the app already in your hand — but switching back to another app breaks context, and one conversation for everything mixes topics together. **muse-wechat-bridge** connects your Muse personal assistant itself (not a bare LLM bot, not a remote-control CLI — the assistant with long-term memory, goals, and reminders) to WeChat, and lets you manage its side chats from inside WeChat: start a topic, switch topics, return to the entry chat — each is one message.

Every reply is verified to belong to the current turn before it is sent back, and the security boundaries are hard-coded: owner only, strangers denied by default.

## Using it in WeChat

Once bound, just chat with Muse in WeChat. With [side-chat routing](examples/muse-hook/SIDECHAT_ROUTING.md) enabled, the bound primary account gets four commands:

| Command | Behavior |
|---|---|
| `新建旁聊〈name〉` | Create a new Muse side chat and auto-select it |
| `切换到〈name〉` | Switch to an existing side chat (numbered choice on duplicate names) |
| `当前旁聊` | Reply with the currently selected side chat |
| `回到微信私聊` | Return to the fixed entry chat |

Ordinary messages continue the selected side chat, and replies come back labelled `【旁聊：name】`. Selection is stored by stable `chat_id`; each task's target is fixed at dispatch, so switching mid-flight never misroutes a result.

## What it does

| Capability | Details |
|---|---|
| **Side chats from WeChat** | Create / switch / current / back-to-entry commands; ordinary messages continue the selected chat |
| **Verified replies** | Each routed task carries a correlation_id; only that turn's actual reply is returned — never an old or manual reply |
| **Idempotent sends** | Send ledger + idempotency keys; redelivery, timeouts, and restarts never execute or send twice |
| **Official QR login** | Tencent iLink / ClawBot channel; no reverse engineering, no personal-account automation |
| **One-sentence deploy** | Send the repo link to your Muse; it deploys itself per [`AGENTS.md`](AGENTS.md), you scan once |
| **Media** | Images, files, and video via the encrypted CDN; PDFs/documents sent in WeChat are actually opened and read |
| **Optional: Mac read-only** | Off by default; only a path you explicitly name in that WeChat message is read, read-only |
| **Optional: scheduled sends** | Off by default; e.g. a daily briefing PDF to the bound account — see [`examples/scheduled-proactive/`](examples/scheduled-proactive/README.md) |

## Quick Start

### Option 1: let your Muse deploy it (recommended)

Send your Muse this one sentence:

```text
Connect WeChat to yourself with muse-wechat-bridge: https://github.com/Me106y/muse-wechat-bridge
```

It follows [`AGENTS.md`](AGENTS.md) in the repo root. You only do two things:

1. **Scan** the QR code it shows you, with WeChat.
2. **Bind the owner**: within 10 minutes of login, send the bot its first message — the first sender becomes Owner (the binding window opens only during deployment; never leave it unattended).

After that, senders outside the allowlist are ignored; approving a new account is only possible in the Muse main chat — the lock that stops strangers from talking their way onto the allowlist.

### Option 2: manual deploy

```bash
git clone https://github.com/Me106y/muse-wechat-bridge.git
cd muse-wechat-bridge
pip install -r requirements.txt   # only hard dependency: cryptography (media CDN)
export ILINK_DATA_DIR=~/.muse-wechat-bridge/data

python3 ilink.py qrcode           # QR image; scan with WeChat
python3 ilink.py login <qrcode-id>
python3 ilink.py bind             # message the bot within 10 minutes to bind owner
python3 ilink.py health           # self-check
```

Pick one driver: the Muse hook driver ([`examples/muse-hook/`](examples/muse-hook/README.md), recommended for production) or the `daemon.py` example driver. See [`AGENTS.md`](AGENTS.md) for details.

## How It Works

```mermaid
flowchart LR
    A[WeChat DM] -->|official iLink| B[muse-wechat-bridge]
    B -->|allowlist check| C{command or message?}
    C -->|create/switch/current/back| D[routing state<br/>selection by chat_id]
    C -->|ordinary message| E[selected side chat]
    D --> E
    E -->|this turn's reply| F[correlation check]
    F -->|idempotent send| A
```

- **Fixed entry**: messages land in a fixed entry chat first; the routing layer decides which side chat they go to. Other allowlisted accounts keep plain direct-reply behavior and cannot create/switch/read files.
- **Verifiable replies**: dispatch generates a correlation_id and only the reply from the exchange carrying it is accepted — never "the last message".
- **No silent loss**: messages are persisted to a pending queue before waking a worker, claimed with an atomic `mv`, recoverable after crashes; bursts merge into one reply.
- **Credentials stay local**: `session.json` and friends live only in your data directory.

## How it compares

| | muse-wechat-bridge | Plain single-session bridge | Unofficial WeChat clients |
|---|---|---|---|
| Access | Official iLink QR login | Official iLink QR login | Reverse-engineered / personal account |
| Conversations | Create/switch/continue side chats in WeChat | Single-session forwarding | Full client features |
| Reply verification | Correlation-checked before return | Usually forwarded as-is | — |
| Security | Strangers denied; scope changes need main-chat confirmation | Varies | Account-restriction risk |
| For whom | People who want Muse itself in WeChat | People who just need one chat window | People who need full WeChat automation |

## Security boundaries

These are hard-coded, not options:

- **Owner-initiated DMs only**; other senders are denied by default. Approving a new account happens only in the Muse main chat — a WeChat message cannot approve itself.
- **Scope expansion needs main-chat confirmation**: Mac read-only, scheduled sends, and similar opt-ins are off by default and each needs your explicit confirmation of purpose and scope.
- **No access** to Gmail, contacts, Moments, or other connectors unless you separately authorize a specific capability.
- **No mass messaging, no subscriptions, no auto-update** (update reminders and self-update are separate opt-ins, off by default).
- The bot only receives messages sent to the bot itself; it cannot read your main-account chats, contacts, or Moments — the protocol has no such endpoints.

## Docs

| Doc | Contents |
|---|---|
| [`AGENTS.md`](AGENTS.md) | Deployment contract for the deploying agent |
| [`examples/muse-hook/`](examples/muse-hook/README.md) | Muse hook driver setup |
| [`examples/muse-hook/SIDECHAT_ROUTING.md`](examples/muse-hook/SIDECHAT_ROUTING.md) | Side-chat routing: commands, correlation, idempotency, timeouts |
| [`examples/scheduled-proactive/`](examples/scheduled-proactive/README.md) | Scheduled proactive-send pattern (opt-in) |
| [`SECURITY.md`](SECURITY.md) | Security notes |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Contributing |
| [`NOTICE.md`](NOTICE.md) | Origin and attribution |

## FAQ

**Does my computer need to stay on?**
No. The bridge runs in Muse's cloud runtime; your Mac being off doesn't affect WeChat chat (the Mac read-only capability needs the Mac online).

**Does login expire?**
iLink session lifetime is unpredictable; when it expires you scan once more. The bridge tells you instead of going silently dark.

**What if someone else messages the bot?**
Denied by default, no reply; their ID lands in a pending list and only your confirmation in the Muse main chat can allowlist them.

**Can it read files on my computer from WeChat?**
Yes, but off by default. After you authorize it in the main chat, only a file/directory you explicitly name in that WeChat message is read, read-only, and the result returned. This is a prompt-level restriction, not a hard sandbox.

**Will it message me proactively?**
Not by default. Only a scheduled purpose you explicitly confirm (e.g. a daily briefing) sends to the bound account. No mass messaging.

## Looking for first real users

All four commands and Mac read-only have been verified end-to-end from WeChat. What we want most now is real deployment feedback: **where deployment got stuck, whether side-chat switching latency is acceptable, and what you'd most like to ask Muse from WeChat.** Open an [Issue](https://github.com/Me106y/muse-wechat-bridge/issues) — every one gets a reply.

## Contributing

Issues and PRs welcome; see [`CONTRIBUTING.md`](CONTRIBUTING.md). Run the tests before changing code:

```bash
python3 -m unittest discover tests
```

## License

[MIT](LICENSE).

This project evolved from the MIT-licensed [wechat-ilink-muse-bridge](https://github.com/gfydfhcf/wechat-ilink-muse-bridge), retaining the original author's copyright and attribution (see [`NOTICE.md`](NOTICE.md)); side-chat routing, security boundaries, and productization are new in this repository. Not an official Tencent or Meta product.
