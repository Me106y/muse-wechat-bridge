# muse-wechat-bridge

[![CI](https://github.com/Me106y/muse-wechat-bridge/actions/workflows/ci.yml/badge.svg)](https://github.com/Me106y/muse-wechat-bridge/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Me106y/muse-wechat-bridge)](https://github.com/Me106y/muse-wechat-bridge/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)

[中文](README.md) | [English](README.en.md) | [日本語](README.ja.md)

**Muse を WeChat に接続し、WeChat の中から Muse のサイドチャットを
新規作成・切り替え・継続できるようにするブリッジ。**

騰訊公式の iLink / ClawBot プロトコルで QR コード認証。リバース
エンジニアリングなし、個人アカウントをぶら下げることもありません。
外出先でアプリに戻る必要はなく、WeChat で送れば WeChat で返って
きます。話題ごとにサイドチャットを分ければ、文脈も混ざりません。

これは素の LLM ボットでも、コーディング CLI のリモコンでもありません。
接続するのは **Muse 本体**——長期記憶を持ち、目標やリマインダーを
管理するパーソナルアシスタントです。だからこのプロジェクトが磨いて
いるのは「本物のアシスタントを WeChat で動かす」ときの落とし穴です：
連投メッセージのマージ、二重送信の防止、期限切れ通知は一度だけ、
キューが黙って消えないこと、そして WeChat 内での複数会話の管理。

## なぜこれか

| 機能 | 内容 |
|---|---|
| **WeChat 内でサイドチャット管理** | `新建旁聊〈名前〉` / `切换到〈名前〉` / `当前旁聊` / `回到微信私聊`。通常メッセージは選択中のサイドチャットを自動継続 |
| **検証済み返信の返却** | ルーティングされるタスクは correlation_id を持ち、対象サイドチャットのそのターンの実際の返信だけが戻ります。古い返信や手動返信の誤送信なし。冪等で重複なし |
| **固い安全境界** | 処理するのはオーナーが自分から始めたプライベートチャットだけ。他の送信者はデフォルト拒否。範囲拡大は Muse のメインチャットでの確認が必須で、WeChat のメッセージが自分の権限を広げることはできません |
| **公式プロトコル、QR ログイン** | 騰訊 iLink チャネル。個人アカウント自動化なし、リバースエンジニアリングによる凍結リスクなし |
| **一文でデプロイ** | リポジトリのリンクを Muse に送るだけ。[`AGENTS.md`](AGENTS.md) に沿って自分でデプロイし、あなたは一度スキャンするだけ |
| **オプトイン機能はデフォルト無効** | 明示指定した Mac ファイルの読み取り専用アクセス、定期的な能動送信（毎日のブリーフィング PDF など）は、いずれも明示的な許可が必要です |

## クイックデプロイ（推奨）

Muse にこの一文を送ってください：

```
muse-wechat-bridge で WeChat を接続して：https://github.com/Me106y/muse-wechat-bridge
```

リポジトリ直下の [`AGENTS.md`](AGENTS.md) に沿ってデプロイが進み、
あなたは QR コードを一度スキャンするだけです。ログイン後、
**10 分以内にボットへ最初のメッセージを送る**よう求められます。
最初に送ったアカウントが Owner になります（バインドウィンドウは
立ち会っている間だけ開けてください）。その後、許可リスト外の人の
メッセージは無視され、ID だけが承認待ちとして記録されます。承認は
Muse のメインチャットでしかできません——他人が会話で許可リストに
入り込むのを防ぐ鍵です。

## WeChat での使い方

バインド後は WeChat でそのまま Muse と会話できます。サイドチャット
ルーティングを有効化すると（
[`examples/muse-hook/SIDECHAT_ROUTING.md`](examples/muse-hook/SIDECHAT_ROUTING.md) 参照）、
バインド済みメインアカウントは 4 つのセッションコマンドも使えます：

| コマンド | 動作 |
|---|---|
| `新建旁聊〈名前〉` | 新しい Muse サイドチャットを作成して選択。WeChat に一度だけ確認 |
| `切换到〈名前〉` | 既存のサイドチャットへ切り替え（同名が複数あれば番号で選択）。以降の通常メッセージはそれを継続 |
| `当前旁聊` | 現在選択中のサイドチャット名を返信 |
| `回到微信私聊` | 固定の入口チャットに戻る。以降は入口で直接返信 |

通常メッセージへの返信は `【旁聊：名前】` とラベル付きで戻ります。
選択は安定した chat_id で保存され、各タスクの宛先はディスパッチ時に
固定されるため、途中で切り替えても実行中タスクは振り替わりません。
WeChat の重複配信、タイムアウト、worker 再起動でも、同じタスクを
二度実行したり古い返信を返したりしません。

## オプトイン機能（デフォルト無効）

どちらも、Muse のメインチャットで範囲を明示確認するまで**無効**です。
WeChat 経由のメッセージが自分の権限を広げることはできません。

- **Mac ファイルの読み取り専用アクセス**：許可後、バインド済み
  メインアカウントがその WeChat メッセージの中でファイル／
  ディレクトリを明示指定した場合に限り、対象サイドチャットが
  その場所を読み取り専用で読み、結果を返せます。変更・削除なし、
  Gmail や連絡先など他のコネクタへの拡大なし。これはプロンプト
  レベルの制限であり、ハードなサンドボックスではありません。
- **定期的な能動送信**：例えば毎日 10:00 に《每日产品快讯》
  （デイリー製品ブリーフィング）PDF と短い一文をバインド済み
  メインアカウントへ能動送信。確認したその用途だけ、バインド済み
  アカウントだけ、一斉送信は決してしません。冪等キーと
  sent-marker で重複を防ぎ、失敗は盲目的に再試行せず報告します。
  汎用パターンは
  [`examples/scheduled-proactive/`](examples/scheduled-proactive/README.md) を参照。

## コア機能

- **リアルタイム長輪詢（ロングポーリング）** — サーバーが接続を
  最大 35 秒保持し、メッセージが来た瞬間に返します。切断時は
  バックオフ再接続。
- **連投マージ** — 送信前に新しいメッセージが来ていないか再確認し、
  最新の文脈で一つの返信にまとめます。機械的に一通ずつ返しません。
- **画像／ファイル／動画の送受信** — 暗号化 CDN 経由、ダウンロードは
  HTTP Range で再開可能。返信と能動送信の両方に対応。ECB は
  プロトコル要件であり、転送暗号化のみで完全性はありません。
  機密ファイルの保護を期待しないでください。
- **「入力中…」表示** — 返信生成中に typing インジケーターが点灯。
- **二重送信なし、受信は重複排除** — 冪等キーと送信台帳。受信は
  message_id でフィルタ。
- **オーナー許可リスト（コードで強制）** — `owner.json` にある
  アカウントだけがアシスタントを起こせます。それ以外は poll 段階で
  破棄され、キューにも入らず、誰も起こしません。許可リスト未設定は
  全員デフォルト拒否。
- **引用メッセージの復元** — WeChat で引用して質問すると、引用元が
  見えます（ローカルの id→本文キャッシュ）。
- **アラートループ＋ health チェック** — トークン期限切れ、poll 失敗、
  キューの詰まりは一度だけ通知し、復旧も報告。`ilink.py health` で
  全状態を監視向きの終了コード付きで確認できます。
- **Markdown レンダリング** — 送信テキストは WeChat クライアントで
  Markdown として描画されます（見出し、太字、コードブロック、表、
  リンクは実測済み。タスクリスト、画像記法、数式は不可。画像は
  `send-image` で）。
- **更新リマインダー（オプトイン）** — 購読すると新 Release が
  WeChat で通知され、`安装更新` と返せばバックグラウンドで
  インストール（全検証→置換、失敗時はロールバック、状態ファイルは
  不可侵）。未購読ならバージョンチェック自体しません。

## アーキテクチャ

```
WeChat ──> iLink サーバー ──getupdates ロングポーリング──> ilink.py poll
                                                              │ バッチを保存
                                                              ▼
                                                      pending キュー ──> Muse / worker
                                                              │ 連投マージ、返信作成
                                                              ▼
                                                      ilink.py send ──> WeChat
サイドチャットルーティング：WeChat コマンド ──> sidechat_route.py が登録
  ──> 入口チャットがディスパッチ ──> 対象サイドチャットが返信
  ──correlation 検証済み──> WeChat
能動送信：スケジューラ ──> ilink.py proactive[-file]（キャッシュ済み context_token）──> WeChat
```

コアクライアント `ilink.py` はフレームワーク非依存で、単体でも
最小の iLink クライアントとして使えます。ポーリングドライバは 2 種：

| ドライバ | 向いている環境 | 入口 |
|---|---|---|
| Muse hook（本番） | Muse ランタイム | `examples/muse-hook/` |
| スタンドアロン daemon（例） | 任意のサーバー / VPS / Docker | `daemon.py` |
| Hybrid（daemon + hook） | hook スケジューリングが抑制される環境 | `ilink.py daemon` + `examples/muse-hook/` |

ドライバは一つだけが動けます。共有ドライバロック
（`ilink-driver.lock`）が強制し、先に起動した方が勝ち、後発は
静かに譲ります。Hybrid は例外で、daemon がポーリングと保存を担い、
hook は worker の起動、アラート、セルフチェックだけを行います。
メンテナンスは単一のディスパッチャ cron（`ilink-dispatch`、2 分ごと）
に集約されています。新規デプロイでジョブを量産しないでください。
詳細は [`examples/muse-hook/README.md`](examples/muse-hook/README.md)
と [`AGENTS.md`](AGENTS.md) を参照。

## 手動クイックスタート

自分で動かしたい場合：

```bash
pip install -r requirements.txt

# 1. QR ログイン（QR 画像のパスが表示されるので WeChat でスキャン）
python3 ilink.py qrcode
python3 ilink.py login <qrcode-id>     # セッションは data/session.json に保存

# 2. オーナーのバインド（必須）：10 分ウィンドウを開き、ボットへ任意のメッセージを送る
python3 ilink.py bind

# 3. ロングポーリング開始（--echo はオウム返しのデモハンドラ）
python3 daemon.py --echo
```

LLM 返信（OpenAI 互換 API 全般）には `--llm` モードと
`LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL` を使います。
自分の VPS/NAS で Docker セルフホストも可能です
（`docker compose up -d`、セッション状態は `./data` ボリューム）。

コマンド早見表：

```bash
python3 ilink.py health                                # 状態セルフチェック
python3 ilink.py poll                                  # poll 1 ラウンド（JSON）
python3 ilink.py send <user_id> <context_token> -      # 返信（本文は stdin）
python3 ilink.py proactive <user_id> -                 # 能動テキスト（stdin）
python3 ilink.py proactive-file <user_id> <path>       # 能動ファイル送信
python3 ilink.py send-image <user_id> <ctx> <path>     # 画像で返信
python3 ilink.py version-check [--notify]              # 最新 Release 確認
python3 ilink.py subscribe <owner_id>                  # 更新リマインダー有効化
python3 ilink.py update-to <tag> [--hook-dir <dir>]    # Release インストール（ロールバック付き）
python3 ilink.py smoke-test [--no-send]                # エンドツーエンドスモークテスト
```

データディレクトリはデフォルト `./data/`（`ILINK_DATA_DIR` で変更可）
で、再起動後も残る場所に置いてください。送信台帳、監査ログ、
pending キュー、連絡先キャッシュがそこにあり、失うと重複排除の
履歴も失います。

## セキュリティに関する注意

- `data/session.json` は**ログイン認証情報**で、パスワードと同等です。
  ローカルにだけ置き（`.gitignore` 済み）、決してコミットや共有を
  しないでください。owner ID、context_token、QR 素材も同様に、
  出力・アップロード禁止です。
- **デフォルト拒否**：`owner.json` がなければ全員拒否。許可リスト外の
  メッセージはキューに入らず、アシスタントを起こさず、メディアも
  ダウンロードされません。承認待ち ID だけが記録されます。
- **範囲変更はメインチャット経由**：新規送信者の承認、セキュリティ
  承認、オプトイン機能（Mac 読み取り専用、定期能動送信、更新購読）
  の有効化は、すべて Muse のメインチャットでの確認が必要です。
  WeChat の会話が自分に権限を与えることはできません。
- **send/proactive は宛先を検証しません**：ローカル CLI の呼び出し元が
  信頼主体です（シェルとセッションを保持）。非ローカルな呼び出し元に
  これらのコマンドを公開しないでください。
- ボットが受け取れるのは**ボット宛に送られた**メッセージだけです。
  メインアカウントのチャット、連絡先、モーメンツは見えません。
  公式プロトコルにそのようなエンドポイントはありません。

## 既知の制限（注意書きを先に）

- **音声メッセージは送信不可**：受信（文字起こし付き）はできますが、
  iLink チャネルはボットの送信音声を黙って破棄するため、
  `send-voice` / `proactive-voice` は偽の成功を避けて無効化して
  います。音声はファイルとして送ってください。
- **ツール呼び出し進捗と送信側引用は不可**：チャネルがこれらの
  メッセージ種別を実装していません（サーバーが生成・描画しないことを
  実測済み）。このプロジェクトは偽装しません。
- **セッション寿命は不確定**：切れたら再スキャンが必要です
  （通知は一度だけ）。
- **能動送信はキャッシュ済み context_token に依存**し、約 1 日で
  切れます。その後はオーナーが WeChat で一通送れば更新され、能動送信が
  復活します。再スキャンは不要です。
- **更新：コードは自動、契約（AGENTS.md）は手動**：新しい AGENTS.md は
  `AGENTS.md.new` にダウンロードされ、手動同期が必要です。
  インストールできるのは Release タグだけです。信頼の錨は GitHub
  アカウントのセキュリティです（ハッシュとコードが同じ release に
  入っており、署名はありません）。

## 最初の実ユーザーを探しています

これは作者自身の Muse + WeChat で毎日動いており、4 つの
サイドチャットコマンド、Mac 読み取り専用アクセス、定期ブリーフィング
配信はすべて WeChat 経由でエンドツーエンド検証済みです。次に必要なのは、
実際にデプロイしてくれる Muse ユーザーです。特に聞きたいのは：
デプロイでどこに詰まったか、サイドチャット切り替えの遅延は許容できるか、
WeChat から Muse に一番何を頼みたいか。フィードバックは
[Issues](https://github.com/Me106y/muse-wechat-bridge/issues) へ。
すべて返信します。

## 謝辞

Me106y が保守・発展させているプロジェクトで、MIT ライセンスの
[gfydfhcf/wechat-ilink-muse-bridge](https://github.com/gfydfhcf/wechat-ilink-muse-bridge)
から派生し、原著作権とライセンスを保持しています。詳細は
[`NOTICE.md`](NOTICE.md) と [`LICENSE`](LICENSE) を参照。
プロトコルは騰訊公式 iLink エコシステム由来です。本プロジェクトは
騰訊や Meta の公式製品ではありません。

## ライセンス

MIT
