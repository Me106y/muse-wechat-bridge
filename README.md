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

<p align="center"><strong>把 Muse 接进微信，还能在微信里新建、切换、续聊 Muse 旁聊。</strong></p>
<p align="center">官方 iLink 扫码接入 · 不逆向 · 不挂个人号 · 一个助理，多个会话，话题不串</p>

<p align="center">
  <a href="#快速开始">快速开始</a> ·
  <a href="#在微信里怎么用">用法</a> ·
  <a href="#工作原理">原理</a> ·
  <a href="#安全边界">安全</a> ·
  <a href="#文档">文档</a> ·
  <a href="https://github.com/Me106y/muse-wechat-bridge/issues">Issues</a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.ja.md">日本語</a>
</p>

<p align="center">
  <img alt="微信消息经 muse-wechat-bridge 路由到 Muse 旁聊" src="docs/readme/hero.svg" width="920">
</p>

---

人在外面时，最顺手的是微信；但切回 App 就断了上下文，一个会话聊所有事，话题又容易串。**muse-wechat-bridge** 把你的 Muse 个人助理本体接进微信——不是裸 LLM 机器人，也不是遥控编程 CLI，而是那个有长期记忆、会管目标和提醒的助理——并且让你在微信里直接管理它的多个旁聊：开新话题、切换话题、回到入口，都是一句话的事。

每条回复回传微信之前都会核实它确实属于当轮任务；安全边界默认写死，只认主人，不认陌生人。

## 在微信里怎么用

绑定后直接在微信里和 Muse 对话。启用[旁聊路由](examples/muse-hook/SIDECHAT_ROUTING.md)后，绑定主号可以用四个命令管理会话：

| 命令 | 行为 |
|---|---|
| `新建旁聊〈名称〉` | 新建一个 Muse 旁聊并自动选中，微信里确认一次 |
| `切换到〈名称〉` | 切到已有旁聊（重名时编号让你选）；之后普通消息都续聊它 |
| `当前旁聊` | 回复当前选中的旁聊名称 |
| `回到微信私聊` | 回到固定入口，后续消息在入口直接回复 |

普通消息自动续聊当前选中的旁聊，回复标注 `【旁聊：名称】` 发回。选择按稳定的 `chat_id` 保存；每条任务在派发时固定目标，即使你中途切换，原任务的结果也会标明旁聊名称后发回。

## 能做什么

| 能力 | 说明 |
|---|---|
| **微信里管理旁聊** | 新建 / 切换 / 当前 / 回到入口四命令，普通消息自动续聊选中旁聊 |
| **回复核实后回传** | 每条路由任务带 correlation_id，只回传目标旁聊当轮的实际回复，不把旧回复或手动回复误发回微信 |
| **幂等防重复** | 发送账本 + 幂等 key；微信重复投递、任务超时、worker 重启都不会把同一任务执行两遍或重复发送 |
| **官方协议扫码接入** | 腾讯 iLink / ClawBot 通道，扫码登录，不逆向、不挂个人号 |
| **一句话部署** | 把仓库链接发给你的 Muse，它按 [`AGENTS.md`](AGENTS.md) 自己完成部署，你只扫一次码 |
| **媒体收发** | 图片、文件、视频经加密 CDN 收发；微信里发的 PDF / 文档会被真正打开阅读 |
| **可选：Mac 指定路径只读** | 默认关闭；你授权后，仅当绑定主号在当条消息里明确指定文件/目录时才只读读取并回微信 |
| **可选：定时主动发送** | 默认关闭；如每天定时向绑定主号发一份简报 PDF + 一句说明，见 [`examples/scheduled-proactive/`](examples/scheduled-proactive/README.md) |

## 快速开始

### 方式一：让你的 Muse 部署（推荐）

把这句话发给你的 Muse：

```text
帮我用 muse-wechat-bridge 把微信接入你：https://github.com/Me106y/muse-wechat-bridge
```

它会按仓库根目录的 [`AGENTS.md`](AGENTS.md) 完成部署，你只需要两步：

1. **扫码**：拿微信扫它展示的二维码并确认。
2. **绑定主人**：登录后 10 分钟内给机器人发第一条消息，第一个发信的账号成为 Owner（绑定窗口只在部署当场开启，不要无人值守地开着）。

之后名单外的人发消息不会被理会；放行新账号只能在 Muse 主聊天里确认——这是防陌生人把自己「聊进」白名单的锁。

### 方式二：手动部署

```bash
git clone https://github.com/Me106y/muse-wechat-bridge.git
cd muse-wechat-bridge
pip install -r requirements.txt   # 唯一硬依赖 cryptography（媒体 CDN 加密）
export ILINK_DATA_DIR=~/.muse-wechat-bridge/data

python3 ilink.py qrcode           # 生成二维码图片，微信扫码
python3 ilink.py login <qrcode-id>
python3 ilink.py bind             # 10 分钟内给机器人发一条消息绑定主人
python3 ilink.py health           # 自检
```

驱动二选一：Muse 环境用 hook 驱动（[`examples/muse-hook/`](examples/muse-hook/README.md)，生产推荐），或用 `daemon.py` 示例驱动验证链路。细节见 [`AGENTS.md`](AGENTS.md)。

## 工作原理

```mermaid
flowchart LR
    A[微信私聊] -->|官方 iLink| B[muse-wechat-bridge]
    B -->|allowlist 检查| C{命令还是普通消息?}
    C -->|新建/切换/当前/回到| D[路由状态<br/>按 chat_id 保存选择]
    C -->|普通消息| E[当前选中的旁聊]
    D --> E
    E -->|当轮回复| F[correlation 核实]
    F -->|幂等发送| A
```

- **入口固定**：微信消息先落到固定入口会话，路由层决定它去哪个旁聊；其他 allowlisted 账号保持原始直回行为，不能新建/切换/读文件。
- **回复可核实**：派发时生成 correlation_id，只接受目标旁聊中携带该 correlation 的那一轮回复，绝不用「最后一条消息」猜测。
- **队列不静默丢失**：消息先落盘 pending 队列再唤醒处理，认领用原子 `mv`，崩溃可恢复；连发消息合并成一轮回复。
- **会话凭据只存本地**：`session.json` 等只放在你自己的数据目录，不上传、不外发。

## 和其他方案的区别

| | muse-wechat-bridge | 普通单会话桥 | 非官方微信客户端 |
|---|---|---|---|
| 接入方式 | 官方 iLink 扫码 | 官方 iLink 扫码 | 逆向协议 / 挂个人号 |
| 会话模型 | 微信里新建/切换/续聊多个旁聊 | 单会话转发，话题易串 | 完整客户端功能 |
| 回复核实 | correlation 核实当轮回复后回传 | 通常直接转发 | — |
| 安全边界 | 默认拒绝陌生人，扩范围须主聊天确认 | 视实现而定 | 账号被限制风险 |
| 适合谁 | 想在微信里用 Muse 本体的人 | 只要一个聊天窗口的人 | 需要完整微信自动化的人 |

## 安全边界

这些是写死的，不是可选项：

- **只处理主人主动发起的私聊**，其他发送者默认拒绝；新账号放行只能在 Muse 主聊天确认，微信里说的不算数。
- **扩范围必须回主聊天确认**：Mac 只读、定时主动发送等可选能力默认关闭，每次开启都要你明确确认用途和范围；微信里的一句话不能扩大自己的权限。
- **不访问** Gmail、通讯录、朋友圈等其他连接器（除非你另行明确授权某个具体能力）。
- **不群发、不订阅、不自动更新**（更新提醒与自更新是独立 opt-in，默认关）。
- 机器人只能收到发给机器人本人的消息，读不到你的主号聊天、联系人或朋友圈——协议就没有这些端点。

## 文档

| 文档 | 内容 |
|---|---|
| [`AGENTS.md`](AGENTS.md) | 部署契约：给部署 agent 的完整步骤与行为规则 |
| [`examples/muse-hook/`](examples/muse-hook/README.md) | Muse hook 驱动接入 |
| [`examples/muse-hook/SIDECHAT_ROUTING.md`](examples/muse-hook/SIDECHAT_ROUTING.md) | 旁聊路由：四命令、correlation 核实、幂等与超时 |
| [`examples/scheduled-proactive/`](examples/scheduled-proactive/README.md) | 定时主动发送通用模式（opt-in） |
| [`SECURITY.md`](SECURITY.md) | 安全说明 |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | 参与贡献 |
| [`NOTICE.md`](NOTICE.md) | 来源与归属 |

## FAQ

**需要一直开着电脑吗？**
不需要。桥跑在 Muse 的云端运行时里，Mac 关机不影响微信对话（Mac 只读能力需要 Mac 在线）。

**登录会过期吗？**
iLink 会话时长不可预测，过期时重新扫一次码即可；桥会主动提醒你重扫，不会静默失联。

**别人给机器人发消息会怎样？**
默认拒绝、不回复，其 ID 只记进待批名单；只有你在 Muse 主聊天里确认后才会放行。

**能在微信里让它读我电脑上的文件吗？**
可以，但默认关闭。你在主聊天授权后，当且仅当你在当条微信消息里明确指定某个文件/目录时，它才只读读取那一处并把结果发回；不修改、不删除。这是 prompt 指令级限制，不是硬沙箱。

**它会主动给我发消息吗？**
默认不会。只有你明确确认某个定时用途（如每日简报）后，才会按确认的范围向绑定主号发送，不群发。

## 正在找首批真实用户

四项命令和 Mac 只读都已做过微信端到端实测。现在最想听到真实部署反馈：**部署卡在哪一步、旁聊切换的延迟能不能接受、你最想从微信里调 Muse 做什么。** 开 [Issue](https://github.com/Me106y/muse-wechat-bridge/issues) 或直接试用后回来留言都行，会逐条回复。

## 贡献

欢迎 Issue 和 PR，见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。改代码前请跑测试：

```bash
python3 -m unittest discover tests
```

## License

[MIT](LICENSE)。

本项目基于 MIT 协议的 [wechat-ilink-muse-bridge](https://github.com/gfydfhcf/wechat-ilink-muse-bridge) 演进而来，保留原作者版权与归属（见 [`NOTICE.md`](NOTICE.md)）；旁聊路由、安全边界与产品化改进为本仓库新增。本项目不是腾讯或 Meta 的官方产品。
