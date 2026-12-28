# A Interface / A側の口仕様（汎用ハーネス接合用）

新SD（Subagent Direct）のパッケージを受け取った側が、自分の汎用ハーネスを
管理画面Aへ接合するための口の仕様。実装言語・配送チャネル・認証方式は
受け取り側が選ぶ。ここで固定するのは、役割・状態・束縛・主張上限だけである。

渡し方はこれでよい：**この文書とパッケージをAIに渡し、「この口仕様に
合わせて繋いでください」と頼む。** 接合の実装は受け取り側のAIが行う。

## 役割

| 役割 | 責務 | やらないこと |
|---|---|---|
| A（管理画面・窓） | 宛先付き依頼の確定、状態表示、返信表示、承認操作 | 担当の実行そのもの |
| ハーネス（B側） | 担当同士の直接連携、実務、成果の報告 | Aの表示・承認の代行 |
| adapter | Aと配送チャネルの間を運ぶ。配送・受領・返信を台帳へ記録 | 本人到達・既読・本人受領の主張 |
| 人（owner） | 介入・承認・障害対応の最終判断 | 通常運転の伝言・中継 |

通常運転ではプログラムが回り、AIや人が起きるのは承認・障害・介入の時だけ、
という形を目標にする。取得・差分判定・反映のような定型処理にAIを毎回
起こさない。

## 口（エンドポイントの形）

パス名は一例。意味が同じなら変えてよい。

| 口 | 意味 | 認証 |
|---|---|---|
| `POST /api/a-requests` | 宛先付き依頼を確定し、通知待ち（queued）にする | owner経路のみ |
| `GET /api/a-requests` | 依頼一覧・状態・返信の表示用取得 | owner経路のみ |
| `POST /api/a-requests/pull` | adapterが通知待ちを引く | adapter用トークン |
| `POST /api/a-requests/report` | adapterが配送・失敗・受領・返信を記録する | adapter用トークン |
| `POST /api/a-requests/approval-request` | 返信後に承認を求める | owner経路のみ |
| `POST /api/a-requests/decide` | 承認／却下 | owner経路のみ（本人確認＋CSRF等） |

表示側（担当の成果→A表示）も同じ考え方でよい：成果は台帳／封筒として
確定し、プログラムが差分だけをAへ反映する。表示は権威なし・実行不可を
明記し、承認や受領と混同しない。

## 依頼の形

```json
{
  "request_id": "req-...",
  "recipient_id": "seat-1",
  "title": "...",
  "body": "...",
  "body_sha256": "<bodyのSHA-256>",
  "requires_approval": false,
  "expires_at": 1234567890,
  "idempotency_key": "..."
}
```

- 宛先はallowlistで固定する。未知の宛先は送信せず保留し、人へ確認する。
- 本文はSHA-256で束縛する。同じ `request_id` でも本文SHAが変われば別物として扱う。
- 冪等keyで二重確定・二重配送を防ぐ。重複通知は抑制し、失敗時だけ再通知を許す。

## 状態と順序

```
確定(confirmed) → 通知待ち(queued) → 配送記録(delivered)
  → 受領記録(ack) → 返信記録(reply) → 承認待ち(approval_pending)
  → 承認／却下(decided)
```

- 工程を飛ばさない。宛先不一致の受領・返信は拒否する。
- 通知失敗は状態を戻さず失敗として記録し、再通知できる形にする。
- 状態は追記専用台帳（hash chain等）から再構成できるようにする。
  台帳は素朴な編集の検出までで、署名ではない。書込者は信頼境界内が前提。
- 返信は返信本文SHAと元依頼SHAの両方に束縛し、A表示時に原文照合できるようにする。

## 主張上限（格上げ禁止）

ここが一番大事で、実装で担保する。

- `queued` はadapter受理まで。本人到達・既読ではない。
- 配送・受領・返信はadapter記録まで。本人性が検証できていない間は
  「本人受領」と言わない。自己申告の真偽値（文字列 `"false"` 等）で
  格上げしない。本人検証フラグは厳密に真の場合だけ有効にする。
- 回答（自己申告）は「回答記録」まで。正式承認は、本人認証を持つ上位経路で、
  指定承認者の一致、scope束縛（依頼・宛先・題名・本文・期限・理由・選択肢・
  承認者のSHA）、期限内、が全部揃った場合だけ成立する。
- 未認証のHTTP境界からは正式承認にできない。常に回答記録へ落とす。
- 表示反映は「表示チェック済み」まで。到達・既読・承認・本人確認・通知成立とは言わない。

## adapterの責務

1. pullで通知待ちを引き、重複（既知の `request_id:body_sha256`）を除く。
2. 宛先ごとの実チャネル（メール、チャット、台帳など）へ配送する。
   チャネルの制約（既存スレッド返信のみ、添付禁止など）は宛先ごとに明記する。
3. 結果をreportで台帳へ戻す。成功・失敗・受領・返信を区別する。
4. 到達不可・失敗時は既存の通常運転を壊さず、静かに保留して再試行できる形にする。
   失敗の連発で人を起こし続けない（抑制・backoff）。
5. 承認・障害・期限など人の判断が要る時だけ、人へ連絡する。

## 接合の合格条件（受け取り側AIへの検収）

- [ ] Aから宛先付き依頼を1件確定でき、queuedとして表示される
- [ ] adapterがpullし、実チャネルへ配送し、deliveredを記録できる
- [ ] 担当の受領・返信がAに表示され、原文SHAと照合できる
- [ ] 宛先不一致・工程飛ばし・期限切れが拒否される
- [ ] 回答だけでは正式承認にならないことを試験で示せる
- [ ] 二重確定・二重配送が冪等keyと重複抑制で防げる
- [ ] 配送失敗時に再通知でき、通常運転（表示反映等）が止まらない
- [ ] 主張上限の文言が画面・台帳・報告の全箇所で守られている

実依頼の往復1件が実証回になる。それまでは「部品完成・配線待ち」と言い、
成立済みとは言わない。

## English summary

This is the A-side interface contract for attaching any generic agent harness
to a management window (A). Fix only the roles, states, hash bindings, and
claim limits; choose your own language, delivery channel, and auth.
Hand this document plus the package to your AI and ask it to wire the
connection. `queued` means adapter-accepted, not delivered to a person;
a self-reported answer is not a formal approval. Formal approval requires
verified identity, the designated approver, a scope hash binding, and an
unexpired request — all together.
