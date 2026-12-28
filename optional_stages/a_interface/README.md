# Optional host interface / 任意接合参考実装

[A_INTERFACE.md](../../A_INTERFACE.md) の意味契約を実装するための参考部品。新SDの純データパッケージと別の任意stageです。既存ハーネスの正規通信・認可・UIを再利用します。A（AI COMPANY）を必要としません。

**このフォルダだけでは実AI接続は完了しません。** HTTPルーティング、正式owner認証、実担当との正規配送、原本取得は利用側に必要です。公開インターネット向けの完成サーバーではありません。

## Components / 部品

| File | Responsibility |
|---|---|
| notify_approval.py | 依頼・通知待ち・配送/受領/返信・承認記録、JSONL台帳 |
| a_request_api.py | 利用側の依頼管理APIクラス、案件束縛・親スコープ |
| parent_enroll.py | 親の公開鍵登録用参考部品（OpenSSLコマンドが必要） |
| a_notify_channel.py | pull/reportの参考・親宛て保留。正規配送は別 |
| dd_poll.py | 定型差分取得の監視参考。deployment-specific fetcherが別途必要 |
| dd_push.py / dd_receiver.py | 表示専用ファイルの検査・反映参考 |
| server.py | 低層のlocalhost通知/承認試験用HTTP境界。A-request APIクラスの全ルートを接続するサーバーではない |
| test_*.py | 独立合成試験 |

## Integration boundary / 接合時の注意

- 既存の権限・担当の対応・案件IDを棚卸しする。参考実装の固定例（席名やチャネルラベル）は汎用設定ではない。利用環境に対応させ、他組織の親が代替配送しない。
- 受信側の正規HTTP境界が親の認可と宛先スコープを検証し、Apiの適切なメソッドを呼ぶ必要がある。公開鍵登録だけでは実接続・本人性の証明にならない。表示用認可と親用認可、owner認可を混用しない。秘密情報は公開しない。
- ownerの正式承認は本人認証とscope、期限を確認する独立経路が必要。server.pyは正式owner認証を提供しない。直接公開しない。
- queuedは通知待ち記録、delivered/ack/replyは観測の区分。通知受付・本人受領・正式承認・表示・実行は互いに代用しない。
- 永続記録・冪等・再起動・失敗時の実挙動は採用するhost側で検収する。通信不明時の無条件再送や新たな起床経路の作成はしない。

## Local tests / 隔離試験

```sh
python3 -m unittest discover
```

Python標準ライブラリ、公開鍵の試験にはOpenSSLが必要。現行3テストファイルには32のtestメソッドが存在する（2026-12-28のソース静的集計）。実行合格数ではない。実AI、認可付き本番通信、既存DB移行、第三者ハーネスでの受入は別。過去の具体的な配線資料は[整理前固定README](https://github.com/orima1995-create/dd-reference-261226/blob/aea8b697c941e51cd6d4a15b2d03d6feea9c6936/optional_stages/a_interface/README.md)に保持。

English: optional reference functions, not a deployed or fully wired HTTP server. Keep real authorization, identity, routing, fetcher and execution in the host; verify each claimed capability separately. No new redistribution licence.
