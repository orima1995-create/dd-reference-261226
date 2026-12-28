# How to use Original SD (B) with an existing agent harness / 旧SD・既存ハーネスへの組み込み方

旧SD（Original SD、従来のDots Direct B）の組み込みガイドです。Bは旧SDの既存設計識別子として維持します。[新SD（通常互換方式）](review_drafts/2026-12-27-native-compatible/README.md)とは実証範囲を区別します。

## 結論：通信部品の導入可否を先に確認

基本コアは合成依頼の保存・ID通知・担当受領・返信保存・状態確認を再現します。[任意追加stage](optional_stages/peer_reports/README.md) は合成2席間の直接通信、担当発報告、認可済み正本返信本文取得を実装・独立評価しています。どちらも実AIの正規接続・本番認証・起動は含まず、既存ハーネスがその部分を供給し、工程・品質・承認を判断します。限定1件の実本番成功は別の非公開認可済み統合であり、STOP/HOLD後の継続接続を保証しません。


| 評価したいもの / Evaluate | リポジトリ直下から / Run from repository root |
| --- | --- |
| 基本通信 / Base | `python -B reproduce.py` (26 tests + fixed workflow examples) |
| 担当間通信・報告・正本返信 / Optional peer stage | `python -B optional_stages/peer_reports/reproduce.py` (66 cases, includes 26 baseline) |
| 実Dots接続 / Live Dots | 非同梱・実環境で正規接続と本人性/継続を別検証 / Not shipped; authorized real adapter and live verification needed |

[具体的な既存ハーネス例 / Concrete harness example](PEER_REPORTS_INTEGRATION.md) — 5 focused local fixture tests.

## 最初に：何があれば役立つのか

既にAI担当を呼び出したり指名したりできる、自分のアプリ・ハーネス・CLIを持っている人向けです。Bはそのハーネスの「仕事を渡して、受領・返信・保留を確実に記録する部分」に入ります。

たとえば、調査担当が稼働中で、検証担当にも正規の指示を送れる環境なら、次の流れを組めます。

```text
本人 → 既存ハーネス：調査を依頼
  ↓
B：依頼を保存し、依頼IDを通知
  ↓
調査担当：自分で受領し、依頼本文を読む → 調査 → 返信保存
  ↓
既存ハーネス：認可済み読取契約で正本返信本文を取得・相関確認、依存関係・権限を判定
  ↓
B：検証担当の依頼を保存し、IDを通知
  ↓
検証担当：自分で受領 → 独立査読 → 返信保存
```

新しい親AIの推論を毎回はさまず、ハーネスが事前の条件に従って次の依頼を発行できる構成です。担当同士が正式に許可された経路で仕事を渡したり、結果を引き続き処理したりする土台になります。基本コアのローカル参照ホストでは送信はowner権限です。任意追加stageでは初期に明示認可した合成2席の直接通信を `peer_setup` → `peer_emit` → `peer_receive` → `peer_read/peer_page` の順で評価できます。利用側が実際の正規権限・工程ルールと最終判断を扱います。

**既存ハーネスで、実AIへの配送・指名・再開が既に可能なら**、その機能を再利用できます。Bだけを入れてもDotsの完全休眠中のAIを起こしたり、非公開仕様を開通させたりすることはできません。

## まず動かす：追加ライブラリ不要

Git と Python 3.12 以上がある場合は、新しい評価用フォルダで次のように取得します。Pythonのコマンド名は環境によって `python3` や `py -3.12` です。既存の業務DBに対して実行しないでください。

```sh
git clone https://github.com/orima1995-create/dd-reference-261226.git
cd dd-reference-261226
python --version
```


Python 3.12以上で、次の3つをそれぞれリポジトリ直下から実行してください。

```sh
python -B examples/local_harness_example.py
python -B reproduce.py
python -B optional_stages/peer_reports/reproduce.py
```

最初の例は、ownerが1件を送信、workerがIDを受領して本文を読み、回答し、保存済みになるまでをローカルの使い捨てDBで確認します。worker自身の計算結果・保存状態を示すもので、ownerが別の正式認可読取APIで正本返信本文を受け取ったことまでは証明しません。出力は `notification: {request_id: ...}`、`claimed: true`、`saved: true`、`state: REPLIED` です。AIの回答部分は固定の合成例です。実際のDots、アカウント、資格情報には接続しません。

2番目は正常4工程・障害分離の再現テスト。3番目は独立した任意追加stageで、既存26件込み66件（26＋新40）の合成試験です。重複計上しません。依存関係は [harness/goal_driver.py](harness/goal_driver.py) が決め、Bが仕事の受け渡しを扱います。Dが失敗しても独立Eが完了し、D/E両方に依存するZは開始しないことを検証します。ここで使う [`goal_driver.py` 33–35行と46–59行](harness/goal_driver.py#L33-L59) の直接SQLite読取等は試験fixtureの結果検証、本番の認可済み本文読取・登録手順ではありません。旧14ファイル整合・26試験と追加stage12試験は合成です。`reproduce.py` の出力 `published:false` は合成実行自体の属性で、公開リポジトリの可視性とは別です。実本番の数値は匿名化した運営者観測であり、実生ログや第三者の実機再現は公開していません。

## 自分の仕組みのどこへ組み込むか

| 既存ハーネスにある役割 | Bに対応する操作・ソース |
| --- | --- |
| 依頼発行と担当割当 | `Direct.send(cap, scope, rid, body, now, ttl)` |
| 配送通知 | `Port.emit(payload)`（依頼IDのみ） |
| 担当側の正規受領 | `Direct.next_hint` / `Direct.claim(cap, scope, rid, payload, now, lease)` |
| 回答の正式保存 | `Direct.reply(cap, scope, rid, reply_id, attempt, body, now)` |
| 依頼側の正本返信本文取得 | 基本コア未搭載。任意追加stageの `reply_read` / `reply_page` でローカル取得を検証。実認証は利用側 |
| 状態確認・不明保留 | `Direct.observation` / `Direct.status`（状態のみ）、events（IDのみ） |
| 次工程の判定・最終成果の合否 | 既存ハーネスの仕事。公開Bは自動配員・最終判断をしない |
| 各操作の認可と原子的永続化 | 自分の正規ホストが `Port.transact(...)` を実装 |

実物の型とメソッドは [engine/direct_core.py](engine/direct_core.py) にあり、[engine/host_cli.py](engine/host_cli.py) はローカルfixture専用の参考実装です。基本コアの `Direct.reply` は保存を行いますが、同コアには依頼側の正式認可読取APIがありません。独立した任意追加stageの `reply_read/page` がローカルの取得契約を示します。`observation/status` とID-only eventsは本文読取の代用になりません。利用側は、認可された依頼者・案件・論理席・世代・request/reply IDを照合し、正式保存済みの返信だけを取得する契約を実環境に接続・検証してください。合成例の直接DB読取はfixture検証に限定し、本番の読取手順・認可の代用にはしないでください。owner/worker権限の分離、正しい担当への紐付け、承認、期限、原子的保存、信頼できる時刻、履歴・停止を利用側の正式なインターフェースに合わせて実装/検証してください。公開fixtureのガードを外したり、実サービスの非公開APIを推測して接続したりしないでください。

導入の順序は (1) 依頼を1件、(2) 正式なworker受領と返信、(3) 依存関係のある2工程以上、(4) 停止・再起動時の記録、(5) 普段の方式との同一案件比較。Bが受領・保存・不明を区別できたからといって、AIが本当に正しい答えを出した、またはユーザーが最終承認したとは数えません。

## AとBの接続境界 / Management signals and intervention

A（AI COMPANY）と既存ハーネスは、Bの共通通信基盤を使う別々の利用側です。BにAの配員・UI・工程判断を移植する必要はありません。

| 利用側が必要とする情報・操作 | 現行公開版の接続点 | 境界 |
| --- | --- | --- |
| 指名依頼・受領・正式返信保存 | Direct.send / claim / reply、Scope | 実担当への正規配送・認証は利用側 |
| 通信状態・返信保存通知・不明状態 | Direct.observation / status、LocalPort.events の REPLY_COMMITTED / DELIVERY_UNKNOWN / WORK_UNKNOWN | 返信本文・障害の業務上の理由・進捗率は含まない |
| 依頼発行前の承認待ち | LocalPort.approval_wait、approval_status、events | ownerが登録するfixture機能。既に発行済みの依頼には登録できない |
| 承認/拒否後の処理 | approval_confirm / approval_reject、guarded_send | 別の承認権限が必要。承認だけで自動送信しない |
| 作業中の担当本人からの相談・障害報告・追加承認要求・進捗 | 基本コア未搭載。任意追加stageの `peer_emit/read/page` | ローカル合成の担当発報告契約。実AI認証・配送、判断・通知は利用側 |
| 影響範囲・独立工程の選択・最終採否 | harness/goal_driver.py と承認試験に固定例 | 本番の任意DAG・進捗判定・UIは利用側 |
| 人間からの個別返信・指示 | 指名依頼および任意追加stageの相関付き報告/回答を再利用 | 実担当への正規接続、認可済みの読取・相談との相関を実環境で別検証 |

参照：[ホスト実装](engine/host_cli.py#L130-L221)、[承認試験](tests/test_approval.py)、[承認scope試験](tests/test_approval_scope.py)、[工程試験](harness/goal_driver.py)。承認イベントには gate_id、request_id、cause、event_utc、expires_utc、scope、event_id、cursor がある。通常のIDイベントには業務内容・任意の進捗フラグはない。承認登録はowner権限、承認/拒否は別の承認権限、送信はowner権限。試験は合成で、実運用の承認権限やworker発の要求を保証しない。

### 利用側の報告契約（任意追加stageで一部合成検証済、実環境の設計は別）

担当者からの個別相談を接続する場合は、案件・工程・担当/世代・要求/イベント識別子、状態種別（障害、相談、判断待ち、承認要求、進捗など）、理由・根拠、必要な判断、影響範囲、再開条件を関連付ける。これは利用側の業務メタデータ設計例です。任意追加stageは相談・障害・承認要求・進捗などの信号と相関・取得を合成検証しますが、任意の業務進捗判定や全項目の実環境実装を意味しません。担当者の報告と利用側が検証した事実、通信状態と業務進捗、承認要求と正式承認を区別する。利用側は依存関係・権限を検証し、必要な工程だけを保留して独立した仕事を継続し、必要な箇所だけ人間に通知する。安全・権限・品質上の全体停止は優先する。既存Bで扱える通信・承認メタデータを再利用し、Aの管理機能や専用UIをBの必須依存にしない。

This is a management-layer integration boundary, not a claim that every signal is already exposed by B. The existing fixture provides transport state, scoped ID events and owner-registered pre-dispatch approval gates. The optional peer/report stage demonstrates a separate local contract for worker-originated in-flight consultation and progress; the real harness validates dependencies, authority and acceptance. An adopter can implement this in their own UI rather than adopt AI COMPANY.

## English summary

If your harness already has an authorized dispatcher, addressable workers and a rule for releasing dependent work, B can be integrated at the request/receipt/state layer: issue an ID, let the chosen worker claim and read the body, store its response, and let your harness release eligible next work once the response is committed. It does not replace authentication, worker startup, scheduling or final acceptance. The unchanged base API stores replies and exposes state/ID events, but has no requester-side canonical body read. The optional peer/report stage exposes `reply_read/page` in an authorized local fixture, plus peer messages/reports. A consuming harness must supply real authenticated integration and validate results rather than reading a fixture database as a production shortcut. The runnable example is a disposable synthetic fixture, not a production adapter. The host-neutral API is in `engine/direct_core.py`; the fixture host and goal driver demonstrate the contract without external credentials or services. Do not repurpose fixture authorization as production authorization or assume cold-wake support.

## Published version boundaries / 公開版の制約

- 旧公開コア `engine/direct_core.py` は変更せず、送信から1〜30秒の共通期限を維持しています。後続の非公開実験で配達期限と作業期限を分離して32秒の実AI返信を正式保存しましたが、旧コア単体では再現できません。追加の任意stageは論理時計のみで期限分離を合成検証します。
- 本文・応答各4,000文字、同一論理席・世代で同時実行1件、FIFO、英数と `_` `-` の2〜80文字の依頼ID。STOPは論理停止で物理実行終了の証明ではありません。不明/HOLDの安全な解除や実運用の登録は別実装。
- `Port` は認可・原子的な保存・イベントの記録を担い、実ホストは信頼できる時刻を提供する必要があります。呼び出し側の任意時刻を本番の時計として信用しないでください。
- ライセンスは未指定です。公開閲覧と実業務への組み込み・再配布の権利を同一視しないでください。

## Optional deadline stage / 任意の期限分離評価

既存coreの再現は今までどおり `python -B reproduce.py`（26/26、正常4/4、意図した障害各2/4）。[追加stage](stages/work_deadline/README.md) は新規の合成fixture専用で、次のコマンドで独立検収済み12件を再現します。新しい評価用フォルダで、下記の固定commitをcheckoutしてstage manifestを照合してください。既存DB・実業務データは使いません。

```sh
git checkout --detach ed908003c90b7471a61cdd9bf6256f39b80708dc
python -B -c "import pathlib,json,hashlib; p=pathlib.Path('stages/work_deadline'); m=json.loads((p/'STAGE_SHA256.json').read_text(encoding='utf-8')); assert all(hashlib.sha256((p/k).read_bytes()).hexdigest().upper()==v for k,v in m.items()); print('stage integrity OK:',len(m))"
python -B -m unittest discover -s stages/work_deadline -p test_work_deadline.py -v
```

送信時に明示する有限の作業期限は配達期限1〜30秒とは別で最大90秒。既存のowner承認窓を超えず、受領前期限切れ・作業期限切れ・STOP・不明配送・権限不一致・再起動HOLDを解除しません。旧coreの既定30秒は変更しません。受領4秒→保存32秒は論理時計上の合成試験で、00:23 JSTの非公開隔離実AI 1/1とは別です。実運用では自前の正規ホスト認可、信頼時刻、実担当の紐付けと配送、正本保存・停止の検証が必要。公開fixtureの権限を本番権限に転用しないでください。

## 現時点の境界

この参照版は、論理席と記録の契約を示すものです。別の非公開・明示認可済み本番接続で1件の正式保存に成功しましたが、その後STOP/HOLDしており、継続接続・全面統合は未証明です。実際のDotsへの導入・安全な長期稼働・高速化・利用枠節約は、実際の利用環境で別々に検証が必要です。READMEの観測ログを参照してください。
