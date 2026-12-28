# Existing harness + Original SD (B): one concrete example / 旧SD・既存ハーネスでの使い方

旧SD（Original SD、従来のDots Direct B）の任意追加stageを説明します。旧SDと新SDの名称・入口は[README](README.md)を参照してください。コード内の識別子と証拠の範囲は変更していません。

**Bを使うと何を作らずに済むのか。** 自前のハーネスで既に呼び出せる担当がいるなら、担当同士の依頼・原文・受領・返信・相談や障害を保存し、正しい相手が後から取り出す通信部品の参考実装を利用できます。Bだけで実Dotsに接続できるわけではありません。以下は公開済み[任意追加stage](optional_stages/peer_reports/README.md)を使った、実AIなしの再現例です。

## 1. 誰が何を担当するか / Who supplies what?

| Bの追加stageが担当すること（合成で検証済み） | 既存ハーネスが引き続き担当すること（実環境では別検証） |
| --- | --- |
| 指定相手への依頼・返信・報告の永続保存 | 実AIを正規に指名・起動・配送・停止する接続 |
| 原文、明示受領、相関ID、状態、履歴の認可済み取得 | 実利用者/担当の認証、正当な権限・接続の管理 |
| 相談・障害・承認希望・進捗影響の記録 | どの仕事を誰に任せるか、独立枝を進めるか、品質判断 |
| 担当を指定した連絡・人間の回答の記録 | 通知・画面・正式な承認とその後の実行 |

**A（AI COMPANY）の画面や個人用システムは不要。** 利用側は既存のものを使います。実接続adapter・実認証は含まれません。

## 2. 実際の流れ / Normal flow on the local fixture

例：調査担当Aが検査担当Bへ原文を渡し、Bが結果を読み戻せる形で返す。人間は必要な相談だけ確認する。

| 順 | 公開stageの操作 | 既存試験が確認する結果 |
| --- | --- | --- |
| 1 | 初期の合成2席と許可対象を登録（`peer_setup`） | 指定した相手以外と自由に通信する設定ではない |
| 2 | Aが`peer_emit`で依頼 | Bの`peer_read`が原文 `first task` を取得 |
| 3 | Bが`peer_receive`で明示受領 | 原文を読んだだけでは受領にならない。受領前の返信は拒否 |
| 4 | Bが元依頼に相関する`peer_emit`の返信を保存 | Aの`peer_read`が原文 `second result` を取得。親AIの伝言はない（合成2プロセス） |
| 5 | 担当が必要判断/障害等を発信、ownerが`peer_page`で回収 | `CONSULT` / `FAILURE` / `APPROVAL_NEEDED` / `PROGRESS` を区別。自己申告は未検証 |
| 6 | 人間の回答を保存 | 回答テキストだけでは正式承認にならず、別の承認ゲートは `WAITING` のまま |

通常のowner→worker依頼で保存された正本返信には別の `reply_read/page` があり、依頼者は対応する正式本文と相関情報を取得できます。これはpeerメッセージの`peer_read/page`とは別の履歴です。既存試験では独立プロセスが正式本文 `Canonical reply` を取得したこと、読み取りだけでは保存内容を変更しないことを確認しています。

## 3. 自分のPCで確認 / Try it

既にこのリポジトリを取得しているなら、Python 3.12以上で以下を実行します。追加pip依存なし。使い捨てローカルDBのみ。

```sh
cd optional_stages/peer_reports
python -B -m unittest -v test_peer_signals.PeerSignals.test_independent_subprocess_actor_roundtrip test_peer_signals.PeerSignals.test_direct_request_receipt_reply_original test_peer_signals.PeerSignals.test_typed_worker_reports_and_human_response_not_approval test_peer_signals.PeerSignals.test_human_response_does_not_open_existing_gate test_canonical_reply.CanonicalReplyRead.test_external_stdio_harness_and_wrong_request_fields
```

期待する端末結果は5件の `... ok`、`Ran 5 tests`、`OK`。上の原文や状態はテスト内で照合される値で、端末に本文を表示するデモではありません。実行時間はPCによって変わります。

全再現は同じフォルダで `python -B reproduce.py`（manifest18/18、合成試験66/66）。参照：[担当間往復と明示受領](optional_stages/peer_reports/test_peer_signals.py#L35-L45)、[別プロセス往復](optional_stages/peer_reports/test_peer_signals.py#L135-L148)、[承認ゲート](optional_stages/peer_reports/test_peer_signals.py#L150-L156)、[正本返信取得](optional_stages/peer_reports/test_canonical_reply.py#L122-L135)。

**本番への導入ではありません。** 実AI・実業務DB・実際の資格情報は使わず、実サービスの内部に接続しません。この合成試験から実AIの起床、実務の速度や費用、固定担当の本人性は保証されません。

## English summary

If your harness can already address and invoke authorized workers, evaluate B as an independent message/receipt/reply/report store. The optional stage stores typed peer messages and reports and exposes scoped original-body retrieval; it does **not** provide a live agent adapter, real authorization, scheduling, workflow judgment, notification UI or final acceptance. The test-driven local scenario exercises a request body `first task`, explicit recipient receipt, correlated reply `second result`, worker-originated reports, a human response that does not grant approval, and canonical reply retrieval by a separate local process. The single command above runs five existing tests; full reproduction runs 66 synthetic cases. None uses an actual AI, external API, account or production data. Keep the optional stage separate from the unchanged base core and do not merge fixture stores into a production database. The licence remains unspecified.
