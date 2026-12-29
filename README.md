# muse-wechat-bridge

[![CI](https://github.com/Me106y/muse-wechat-bridge/actions/workflows/ci.yml/badge.svg)](https://github.com/Me106y/muse-wechat-bridge/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Me106y/muse-wechat-bridge)](https://github.com/Me106y/muse-wechat-bridge/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)

[中文](README.md) | [English](README.en.md) | [日本語](README.ja.md)

**把 Muse 接进微信，还能在微信里新建、切换、续聊 Muse 旁聊。**

扫码授权，走腾讯官方 iLink / ClawBot 协议，不逆向、不挂个人号。
人在外面时不用切回 App：在微信里发消息，Muse 就在微信里回；
不同话题开不同旁聊，上下文不串。

这不是一个裸 LLM 机器人，也不是微信遥控编程 CLI。它接的是
**Muse 个人助理本体**——有长期记忆、会管目标和提醒的那个助理。
所以这个项目打磨的重点，是「一个真实助理跑在微信上」会踩的坑：
连发合并、防重复发送、过期单次提醒、消息队列不静默丢失，
以及在微信里管理多个会话。

## 为什么用它

| 能力 | 说明 |
|---|---|
| **微信里管理旁聊** | `新建旁聊〈名称〉` / `切换到〈名称〉` / `当前旁聊` / `回到微信私聊`，普通消息自动续聊当前选中的旁聊 |
| **回复核实后回传** | 每条路由任务带 correlation_id，只回传目标旁聊当轮的实际回复，不把旧回复或手动回复误发回微信；幂等防重复 |
| **安全边界写死** | 只处理主人主动发起的私聊，其他发送者默认拒绝；扩范围必须回 Muse 主聊天确认，微信里说的不算数 |
| **官方协议扫码接入** | 腾讯 iLink 通道，扫码登录，不挂个人号、没有逆向封号风险 |
| **一句话部署** | 把仓库链接发给你的 Muse，它按 [`AGENTS.md`](AGENTS.md) 自己完成部署，你只扫一次码 |
| **可选能力，默认关闭** | 指定路径的 Mac 文件只读、定时主动发送（如每日快讯 PDF），都要你明确授权才开 |

## 快速部署（推荐）

把这句话发给你的 Muse：

```
帮我用 muse-wechat-bridge 把微信接入你：https://github.com/Me106y/muse-wechat-bridge
```

它会按仓库根目录的 [`AGENTS.md`](AGENTS.md) 完成部署，你只需要
在扫码那一步拿微信扫一下。登录后它会请你在 **10 分钟内给机器人
发第一条消息**完成主人绑定：第一个发信的账号成为 Owner
（绑定窗口只在部署当场开启，不要无人值守地开着）。
之后名单外的人发消息不会被理会，其 ID 只记进待批名单；
放行只能在 Muse 主聊天里确认——这是防陌生人把自己
「聊进」白名单的锁。

## 在微信里怎么用

绑定后直接在微信里和 Muse 对话。启用旁聊路由后（见
[`examples/muse-hook/SIDECHAT_ROUTING.md`](examples/muse-hook/SIDECHAT_ROUTING.md)），
绑定主号还可以用四个命令管理会话：

| 命令 | 行为 |
|---|---|
| `新建旁聊〈名称〉` | 新建一个 Muse 旁聊并自动选中，微信确认一次 |
| `切换到〈名称〉` | 切到已有旁聊（重名时编号让你选）；之后普通消息都续聊它 |
| `当前旁聊` | 回复当前选中的旁聊名称 |
| `回到微信私聊` | 回到固定入口，后续消息在入口直接回复 |

普通消息的回复会标注 `【旁聊：名称】` 发回。选择按稳定的
chat_id 保存；每条任务在派发时固定目标，即使你中途切换，
原任务的结果也标明旁聊名称后发回。微信重复投递、任务超时
或 worker 重启时，不会把同一任务执行两遍、不会发回旧答复。

## 可选能力（默认关闭，需你授权）

下面两项都**默认不启用**，且只能由你在 Muse 主聊天里
明确确认范围后开启；微信里的一句话不能扩大自己的权限。

- **Mac 指定路径只读**：你授权后，当且仅当绑定主号在当条微信
  消息里明确指定某个文件/目录时，目标旁聊才可只读读取该位置
  并把结果回微信。不修改、不删除，不扩大到 Gmail、通讯录等
  其他连接器。这是 prompt 指令级限制，不是硬沙箱。
- **定时主动发送**：例如每天 10:00 向绑定主号主动发送一份
  《每日产品快讯》PDF 和一句简短说明。仅限你确认的那一个
  用途、只发绑定主号、不群发；用幂等 key + sent-marker
  防重复，失败不盲目重试。通用模式见
  [`examples/scheduled-proactive/`](examples/scheduled-proactive/README.md)。

## 核心特性

- **长轮询实时收消息** — 服务端 hold 住连接最长 35s，有消息立即
  返回，延迟秒级；断线退避重连。
- **连发消息合并** — 回复发出前复查有没有新消息进来，有就合并
  成一轮、按最新上下文只回一条，不逐条机械回复。
- **图片 / 文件 / 视频收发** — 走加密 CDN 上传下载，下载支持
  HTTP Range 断点续传；回复和主动推送两种模式都支持。
  ECB 为协议要求，仅做传输加密，不提供完整性，敏感文件不
  建议走此通道。
- **「正在输入」状态** — 回复生成期间自动亮起 typing 指示。
- **发送防重复 + 入站去重** — 发送带幂等 key 与账本，失败不
  手动重试；入站按 message_id 过滤重复投递。
- **主人白名单（代码层强制）** — 只有 `owner.json` 名单内的
  微信号能唤醒助理；名单外消息在 poll 阶段丢弃、不入队不唤醒；
  没配名单时默认拒绝所有人。
- **引用消息还原** — 微信里引用一条消息提问，助理能看到被引
  原文（本地缓存 id→原文）。
- **告警闭环 + health 自检** — 授权过期、轮询失败、队列卡住
  都会告警，恢复后报平安；`ilink.py health` 一条命令看全状态，
  退出码可直接接监控。
- **Markdown 渲染** — 出站文本在微信客户端按 Markdown 渲染
  （标题、粗体、代码块、表格、链接等实测可用；任务列表、
  图片语法、公式不支持，发图请用 `send-image`）。
- **更新提醒（可选）** — 订阅后有新 Release 时在微信里通知，
  回「安装更新」即后台安装（先校验、再替换、失败回滚，
  状态文件不碰）。不订阅则完全不查版本。

## 架构

```
微信 ──> iLink 服务器 ──getupdates 长轮询──> ilink.py poll
                                                  │ 新消息落盘
                                                  ▼
                                          pending 队列 ──> Muse / worker
                                                  │ 合并连发、生成回复
                                                  ▼
                                          ilink.py send ──> 微信
旁聊路由：微信命令 ──> sidechat_route.py 登记 ──> 入口旁聊派发
          ──> 目标旁聊回复 ──correlation 核实──> 微信
主动发送：定时任务 ──> ilink.py proactive[-file]（缓存 context_token）──> 微信
```

核心客户端 `ilink.py` 不依赖任何框架，单独拿走就是一个极简
iLink 客户端。两种轮询驱动：

| 方式 | 适合 | 入口 |
|---|---|---|
| Muse hook（生产在用） | Muse 运行时 | `examples/muse-hook/` |
| 独立守护进程（示例） | 任何服务器 / VPS / Docker | `daemon.py` |
| Hybrid（daemon + hook 分工） | hook 调度会被压住的环境 | `ilink.py daemon` + `examples/muse-hook/` |

两种驱动只能二选一，由共享驱动锁（`ilink-driver.lock`）强制：
先跑起来的赢，后到的安静让路。Hybrid 是例外：daemon 常驻
轮询落盘，hook 只干唤醒 worker、告警和自检。维护任务并成
一个分发器 cron（`ilink-dispatch`，每 2 分钟），新部署不要
再建一堆分开的任务。细节见
[`examples/muse-hook/README.md`](examples/muse-hook/README.md)
与 [`AGENTS.md`](AGENTS.md)。

## 手动快速开始

不想走一句话部署，也可以自己跑：

```bash
pip install -r requirements.txt

# 1. 扫码登录（打印二维码图片路径，用微信扫）
python3 ilink.py qrcode
python3 ilink.py login <qrcode-id>     # 登录态存入 data/session.json

# 2. 绑定主人（必需）：开启 10 分钟绑定窗口，然后给机器人发一条任意消息
python3 ilink.py bind

# 3. 起长轮询（--echo 是演示 handler，收到什么回什么）
python3 daemon.py --echo
```

想让回复来自大模型（OpenAI 兼容接口），换 `--llm` 模式，
配置走环境变量 `LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL`。
也可以用 Docker 在自己的 VPS / NAS 上自托管 `daemon.py`
（`docker compose up -d`，登录态存在 `./data` 卷里）。

常用命令速查：

```bash
python3 ilink.py health                                # 状态自检
python3 ilink.py poll                                  # 拉一轮新消息（JSON）
python3 ilink.py send <user_id> <context_token> -      # 发回复（正文走 stdin）
python3 ilink.py proactive <user_id> -                 # 主动推送（正文走 stdin）
python3 ilink.py proactive-file <user_id> <文件路径>    # 主动推送文件
python3 ilink.py send-image <user_id> <ctx> <图片路径>  # 回复一张图片
python3 ilink.py version-check [--notify]              # 查最新 Release
python3 ilink.py subscribe <owner_id>                  # 开通更新提醒
python3 ilink.py update-to <tag> [--hook-dir <dir>]    # 装指定 Release（失败回滚）
python3 ilink.py smoke-test [--no-send]                # 端到端冒烟自检
```

数据目录默认 `./data/`，可用 `ILINK_DATA_DIR` 覆盖，必须落在
重启/替换后仍保留的位置：发送账本、审计日志、pending 队列、
contacts 缓存都在里面，丢了就丢了去重历史。

## 安全说明

- `data/session.json` 是**登录凭证**，等同于密码：只留在本地，
  已写进 `.gitignore`，永远不要提交、不要分享。owner ID、
  context_token、二维码材料同理，永不输出/上传。
- **默认拒绝**：没配 `owner.json` 时拒绝所有人；名单外消息
  不入队、不唤醒、不下载媒体，只记待批 ID 等你人工确认。
- **扩范围要回主聊天**：新发送者批准、安全批准、开启可选
  能力（Mac 只读、定时主动发送、订阅更新），都必须在
  Muse 主聊天确认；微信对话里的请求不能给自己扩权。
- **send/proactive 不校验收件人**：本地 CLI 调用者即被信任
  主体（须持有本机 shell 与 session），不要把这些命令暴露给
  非本地调用方。
- 机器人只能收到**主动发给机器人**的消息，看不到你的主号
  聊天、通讯录、朋友圈——官方协议里没有这些端点。

## 已知限制（先说丑话）

- **发不出语音条**：机器人能收语音（带转写），但 iLink 通道会
  静默丢弃机器人发出的语音，`send-voice` / `proactive-voice`
  已禁用以免假成功；想「出声」可把音频当文件发送。
- **工具调用进度、出站引用发不出去**：通道侧未接这两类消息，
  实测服务端不生成或不渲染，本项目不做冒充实现。
- **登录态寿命不确定**：过期需重新扫码（本项目做到「过期只
  通知一次」）。
- **主动推送依赖缓存的 context_token**，约一天过期；过期后
  需主人在微信发一条消息刷新，推送才恢复。不用重新扫码。
- **更新：代码可自动升，契约（AGENTS.md）不行**：新版契约会
  下载到 `AGENTS.md.new` 备查，需对照手动同步。只装 Release
  tag，不认任意链接；更新校验的信任锚是 GitHub 账号安全
  （hash 与代码同出一个 release，无签名）。

## 正在找首批真实用户

这个项目在作者自己的 Muse + 微信上每天跑，四项旁聊操作与
Mac 指定路径只读、定时快讯投递都做过微信端到端实测。现在想
找几位 Muse 用户真实部署一遍，尤其想听：部署卡在哪一步、
旁聊切换的延迟能不能接受、你最想从微信里调 Muse 做什么。
反馈请开 [Issue](https://github.com/Me106y/muse-wechat-bridge/issues)，
会逐条回。

## 致谢

本项目由 Me106y 维护和演进，基于 MIT 许可证的
[gfydfhcf/wechat-ilink-muse-bridge](https://github.com/gfydfhcf/wechat-ilink-muse-bridge)
衍生，保留原作者版权与许可证，详见 [`NOTICE.md`](NOTICE.md)
与 [`LICENSE`](LICENSE)。协议来自腾讯官方 iLink 生态。
本项目不是腾讯或 Meta 的官方产品。

## License

MIT
