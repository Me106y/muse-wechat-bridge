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

<p align="center"><strong>Muse を WeChat に接続し、WeChat の中から Muse のサイドチャットを作成・切替・継続できます。</strong></p>
<p align="center">公式 iLink QR ログイン · リバースエンジニアリングなし · 個人アカウント自動化なし · 1つのアシスタント、複数の会話</p>

<p align="center">
  <a href="#クイックスタート">クイックスタート</a> ·
  <a href="#wechat-での使い方">使い方</a> ·
  <a href="#仕組み">仕組み</a> ·
  <a href="#セキュリティ境界">セキュリティ</a> ·
  <a href="#ドキュメント">ドキュメント</a> ·
  <a href="https://github.com/Me106y/muse-wechat-bridge/issues">Issues</a> ·
  <a href="README.md">中文</a> ·
  <a href="README.en.md">English</a>
</p>

<p align="center">
  <img alt="WeChat のメッセージが muse-wechat-bridge 経由で Muse のサイドチャットへ" src="docs/readme/hero.svg" width="920">
</p>

---

外出先で一番手近なのは WeChat です。しかしアプリを切り替えると文脈が途切れ、1つの会話ですべてを話すと話題が混ざります。**muse-wechat-bridge** は、あなたの Muse パーソナルアシスタント本体（裸の LLM ボットでも、リモート操作 CLI でもなく、長期記憶・目標・リマインダーを持つアシスタント）を WeChat に接続し、WeChat の中から複数のサイドチャットを管理できるようにします。話題を開く、切り替える、入口に戻る——どれも一文です。

返信は当ターンのものだと検証してから WeChat へ戻され、セキュリティ境界は固定です。オーナーのみ、他人はデフォルト拒否。

## WeChat での使い方

バインド後は WeChat でそのまま Muse と会話できます。[サイドチャット・ルーティング](examples/muse-hook/SIDECHAT_ROUTING.md)を有効にすると、バインドしたメインアカウントで4つのコマンドが使えます：

| コマンド | 動作 |
|---|---|
| `新建旁聊〈名前〉` | 新しい Muse サイドチャットを作成して自動選択 |
| `切换到〈名前〉` | 既存のサイドチャットへ切替（同名時は番号で選択） |
| `当前旁聊` | 現在選択中のサイドチャット名を返信 |
| `回到微信私聊` | 固定の入口チャットに戻る |

通常メッセージは選択中のサイドチャットを継続し、返信は `【旁聊：名前】` 付きで戻ります。選択は安定した `chat_id` で保存され、各タスクの宛先は送信時に固定されるため、途中で切り替えても結果は誤配されません。

## できること

| 機能 | 説明 |
|---|---|
| **WeChat でサイドチャット管理** | 作成 / 切替 / 現在 / 入口へ戻るの4コマンド、通常メッセージは選択中チャットを継続 |
| **検証済み返信** | 各タスクに correlation_id。当ターンの実際の返信だけを戻し、古い返信や手動返信を誤送しません |
| **冪等送信** | 送信台帳 + 冪等キー。再送・タイムアウト・再起動でも二重実行・二重送信しません |
| **公式 QR ログイン** | Tencent iLink / ClawBot チャネル。リバースエンジニアリングなし、個人アカウント自動化なし |
| **一文デプロイ** | リポジトリのリンクを Muse に送るだけ。[`AGENTS.md`](AGENTS.md) に沿って自分でデプロイし、あなたは一度スキャンするだけ |
| **メディア** | 画像・ファイル・動画を暗号化 CDN で送受信。WeChat で送られた PDF / ドキュメントは実際に開いて読みます |
| **任意：Mac 指定パス読み取り専用** | デフォルト無効。その WeChat メッセージで明示したパスだけを読み取り専用で読みます |
| **任意：定期プロアクティブ送信** | デフォルト無効。例：毎日のブリーフィング PDF をバインドアカウントへ。[`examples/scheduled-proactive/`](examples/scheduled-proactive/README.md) 参照 |

## クイックスタート

### 方法1：Muse にデプロイさせる（推奨）

Muse にこの一文を送ってください：

```text
muse-wechat-bridge で WeChat を接続して：https://github.com/Me106y/muse-wechat-bridge
```

リポジトリ直下の [`AGENTS.md`](AGENTS.md) に沿ってデプロイします。あなたの作業は2つだけ：

1. **スキャン**：表示された QR コードを WeChat で読み取る。
2. **オーナーバインド**：ログイン後10分以内にボットへ最初のメッセージを送る。最初の送信者が Owner になります（バインド窓はデプロイ時のみ開きます。無人で開けたままにしないでください）。

以降、許可リスト外の送信者は無視されます。新規アカウントの承認は Muse のメインチャットでのみ可能です——他人が会話で許可リストに入り込むのを防ぐ鍵です。

### 方法2：手動デプロイ

```bash
git clone https://github.com/Me106y/muse-wechat-bridge.git
cd muse-wechat-bridge
pip install -r requirements.txt   # 必須依存は cryptography のみ（メディア CDN）
export ILINK_DATA_DIR=~/.muse-wechat-bridge/data

python3 ilink.py qrcode           # QR 画像を生成、WeChat でスキャン
python3 ilink.py login <qrcode-id>
python3 ilink.py bind             # 10分以内にボットへ送信してオーナーをバインド
python3 ilink.py health           # セルフチェック
```

ドライバはどちらか一方：Muse フックドライバ（[`examples/muse-hook/`](examples/muse-hook/README.md)、本番推奨）か `daemon.py` サンプルドライバ。詳細は [`AGENTS.md`](AGENTS.md) を参照。

## 仕組み

```mermaid
flowchart LR
    A[WeChat DM] -->|公式 iLink| B[muse-wechat-bridge]
    B -->|allowlist チェック| C{コマンド or メッセージ?}
    C -->|作成/切替/現在/戻る| D[ルーティング状態<br/>chat_id で選択保存]
    C -->|通常メッセージ| E[選択中のサイドチャット]
    D --> E
    E -->|当ターンの返信| F[correlation 検証]
    F -->|冪等送信| A
```

- **固定入口**：メッセージはまず固定の入口チャットに届き、ルーティング層が宛先サイドチャットを決めます。他の許可アカウントは通常の直接返信のままで、作成・切替・ファイル読み取りはできません。
- **検証可能な返信**：送信時に correlation_id を生成し、それを含む交換の返信だけを受け付けます。「最後のメッセージ」での推測はしません。
- **静かな消失なし**：メッセージはワーカーを起こす前に pending キューへ保存され、原子的な `mv` で取得、クラッシュ後も回復可能。連投は1回の返信にまとめられます。
- **認証情報はローカルのみ**：`session.json` などはあなたのデータディレクトリにだけ保存されます。

## 他の方式との違い

| | muse-wechat-bridge | 通常の単一セッション橋 | 非公式 WeChat クライアント |
|---|---|---|---|
| 接続方式 | 公式 iLink QR ログイン | 公式 iLink QR ログイン | リバースエンジニアリング / 個人アカウント |
| 会話モデル | WeChat でサイドチャットを作成・切替・継続 | 単一セッション転送 | フルクライアント機能 |
| 返信検証 | correlation 検証後に返送 | 通常はそのまま転送 | — |
| セキュリティ | 他人はデフォルト拒否、範囲拡大はメインチャット確認必須 | 実装次第 | アカウント制限のリスク |
| 向いている人 | Muse 本体を WeChat で使いたい人 | チャット窓が1つあればよい人 | WeChat 自動化が丸ごと必要な人 |

## セキュリティ境界

これらは固定で、オプションではありません：

- **オーナーが開始した DM のみ**処理し、他の送信者はデフォルト拒否。新規アカウントの承認は Muse メインチャットでのみ可能で、WeChat メッセージが自分を承認することはできません。
- **範囲拡大はメインチャット確認必須**：Mac 読み取り、定期送信などの任意機能はデフォルト無効で、目的と範囲の明示確認が必要です。
- Gmail、連絡先、モーメンツ等の他コネクタには**アクセスしません**（具体的な機能を別途明示承認した場合を除く）。
- **一斉送信・購読・自動更新なし**（更新通知と自己更新は別々の opt-in で、デフォルト無効）。
- ボットはボット宛てのメッセージだけを受信します。メインアカウントのチャット、連絡先、モーメンツは読めません——プロトコルにそのエンドポイントがありません。

## ドキュメント

| ドキュメント | 内容 |
|---|---|
| [`AGENTS.md`](AGENTS.md) | デプロイ担当エージェント向けの契約 |
| [`examples/muse-hook/`](examples/muse-hook/README.md) | Muse フックドライバのセットアップ |
| [`examples/muse-hook/SIDECHAT_ROUTING.md`](examples/muse-hook/SIDECHAT_ROUTING.md) | サイドチャット・ルーティング：コマンド、correlation、冪等、タイムアウト |
| [`examples/scheduled-proactive/`](examples/scheduled-proactive/README.md) | 定期プロアクティブ送信パターン（opt-in） |
| [`SECURITY.md`](SECURITY.md) | セキュリティ注記 |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | コントリビューション |
| [`NOTICE.md`](NOTICE.md) | 由来と帰属 |

## FAQ

**パソコンを付けっぱなしにする必要がありますか？**
いいえ。橋は Muse のクラウドランタイムで動きます。Mac がオフでも WeChat 会話に影響しません（Mac 読み取り機能には Mac のオンラインが必要です）。

**ログインは切れますか？**
iLink セッションの寿命は予測できません。切れたらもう一度スキャンするだけです。橋は黙って止まらず、知らせます。

**他の人がボットにメッセージしたら？**
デフォルト拒否で返信なし。ID は保留リストに入り、Muse メインチャットでのあなたの確認でのみ許可されます。

**WeChat からパソコンのファイルを読めますか？**
はい、ただしデフォルト無効。メインチャットで承認後、その WeChat メッセージで明示したファイル/ディレクトリだけを読み取り専用で読み、結果を返します。これはプロンプトレベルの制限で、ハードサンドボックスではありません。

**プロアクティブにメッセージが来ますか？**
デフォルトでは来ません。明示確認した定期用途（例：毎日のブリーフィング）だけがバインドアカウントへ送信します。一斉送信はしません。

## 最初の実ユーザーを探しています

4コマンドと Mac 読み取りは WeChat からエンドツーエンドで検証済みです。今一番欲しいのは実際のデプロイ feedback：**どこで詰まったか、サイドチャット切替の遅延は許容できるか、WeChat から Muse に何を頼みたいか。** [Issue](https://github.com/Me106y/muse-wechat-bridge/issues) を開いてください。すべて返信します。

## コントリビューション

Issue と PR を歓迎します。[`CONTRIBUTING.md`](CONTRIBUTING.md) を参照。コード変更前にテストを実行してください：

```bash
python3 -m unittest discover tests
```

## License

[MIT](LICENSE)。

本プロジェクトは MIT ライセンスの [wechat-ilink-muse-bridge](https://github.com/gfydfhcf/wechat-ilink-muse-bridge) から発展し、原作者の著作権と帰属を保持しています（[`NOTICE.md`](NOTICE.md) 参照）。サイドチャット・ルーティング、セキュリティ境界、製品化は本リポジトリの新規追加です。Tencent または Meta の公式製品ではありません。
