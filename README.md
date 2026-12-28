# Subagent Direct (SD) — 旧SD / Original independent reference

> **名称変更 / Project rename (2026-12-28):** サブエージェント・ダイレクト（Subagent Direct、SD）へ名称を変更しました。従来の独自通信エンジン「Dots Direct B / DD」を **旧SD（B）**、既存の正規通信を利用する通常互換方式「B′」を **新SD（B′）** と呼びます。両者の目的は同じですが、通信方式・実装・実証範囲は別です。履歴、固定コミット、リポジトリURL、コード内の既存識別子は互換性と検証のため保持します。名称変更は実接続・機能追加・完成認定ではありません。
>
> The project is now named **Subagent Direct (SD)**. The original independent transport is **Original SD (旧SD, B)**; the native-compatible approach is **New SD (新SD, B′)**. Historical names, identifiers and fixed version links remain for provenance. This is a naming change, not a new implementation or production-readiness claim.

| 方式 | 役割 | 入口 |
| --- | --- | --- |
| 旧SD / Original SD | 独自の通信・受領・返信保存・状態の独立参照 | このREADME、[組み込みガイド](INTEGRATION.md) |
| 新SD / New SD | 正規の通常担当間通信＋任意共有記録、信号・進行監査 | [新SD公開レビュー候補](review_drafts/2026-12-27-native-compatible/README.md) |

## 2026-12-28｜新SDの汎用入口 / New SD generic harness entrance

既存ハーネス向けの純データJSON入口、最小導入例、最新の実務反映観測を追加しました。Aや特定の保存先を必須とせず、既存の認可済み通信を利用する構成です。実通信・認証・起床・正式承認の機能は同梱しません。

[New SD README](review_drafts/2026-12-27-native-compatible/README.md) · [Harness integration](review_drafts/2026-12-27-native-compatible/HARNESS.md) · [Evidence update](review_drafts/2026-12-27-native-compatible/EVIDENCE.md)

The existing Original SD engine and historical evidence are unchanged. New SD remains a review candidate.

## 2026-12-27｜新SDの公開レビュー候補 / New SD review candidate

前身Bの実験から生まれた、既存の正規通信と任意の共有場所にSD記録を合わせる方式を、[新SDの別パッケージ](review_drafts/2026-12-27-native-compatible/README.md)として公開しました。原点・成功・失敗・方針転換・進行役の設計・未解決10項目を公開レビュー用に整理しています。既存の独立エンジンや試験を置換するものではなく、実本番接続が完成したという宣言ではありません。

A separate [native-compatible review candidate](review_drafts/2026-12-27-native-compatible/README.md) explains the predecessor experiments, failures and design pivot, includes standalone pure-data components and a review agenda, and proposes a fixed completion-review role. It does not replace the reference engine or claim production readiness. The [predecessor snapshot](https://github.com/orima1995-create/dd-reference-261226/tree/46e94595b0f5cfcb224eee0500d87162e47e727f) remains available.

Unofficial personal-development reference; not an OpenAI product or endorsed by a platform. Evaluation source, not a production authentication or agent-launcher implementation. No public redistribution licence has been specified.

## なぜ作ったのか：GPTの利用枠不足から、Dotsの親依存へ / Why this exists: from GPT usage constraints to the Dots parent bottleneck

**GPTを使い続けたい。しかし利用枠が足りない。Dotsを使えば仕事は続けられると思ったが、今度は親Dotが品質と継続性の障害になった。SUBAGENT DIRECTは、この具体的な利用上の痛点を解消するための個人開発です。**

時計の研究、資料調査、記事制作、内製開発にChatGPTを使ってきた開発者は、チャットとWorkの統合以降、調査・実行・検証を重ねると短時間で利用枠が尽きることに困っていました。そこで既存の契約・利用可能な資源の範囲で仕事を続けるため、複数の担当AIに委任できるDotsを活用しました。しかし実務では次の問題が生じました。

| Dotsで困ったこと | 実務への影響 |
| --- | --- |
| 担当本人に直接指示・相談しにくい | 親の解釈・取り次ぎによって指示が変わり、担当の原文や根拠も見えにくい |
| 親の判断・成果品質が期待に届かない | 調査漏れや誤った結論を利用者が発見し、再調査・検査・修正を指示する必要がある |
| 途中で指示待ち・完了扱いになる | 当初の目的が未達でも案件が止まり、残りを人間が確認して再指示する |
| 担当間の連携や再開が続かない | 一部工程の障害が他の仕事にも波及し、追加の親手番・起動・催促が必要になる |
| 人間がAIの世話をし続ける | 本来の仕事ではなく伝言・管理・手戻りに時間と限られた利用枠を費やす |

**第一目的はDotsを捨てることでも、新しいAIチーム管理製品を作ることでもなく、Dotsを実務で使い続けられる品質・継続性へ近づけること。** 新規の有料APIや他サービスへの全面移行は前提としません。既存技術は再利用し、同じDotsの正規接続・利用条件・品質・継続性を満たせるかで比較します。通信や工程管理の類似機能があるだけでは、この問題の解決を意味しません。

これは開発者の利用経験と設計動機です。内部のトークン配分、サービス間の利用枠の共用・独立、モデルの性能差を公式仕様や同条件実測として断定しません。利用制限の回避は目的ではありません。

**English:** ChatGPT was the developer's main tool for research, writing and software development. In the developer's experience, available usage capacity began to run out quickly following the integration of chat and Work. Dots offered delegated work within existing resources, but dependence on the parent Dot introduced a different problem: degraded practical quality, reinterpreted instructions, missing evidence, premature completion and waits for further instructions. The user repeatedly had to relay, correct and restart work. SUBAGENT DIRECT is a painkiller for this specific GPT/Dots workflow, not an attempt to replace Dots or invent another general-purpose framework. Existing tools are welcome if they solve the same authorized Dots access, quality, continuity and resource constraints. These are user-reported experiences, not independently measured quota accounting or model-quality comparisons, and not an attempt to bypass limits.

## B単品で何を変えるのか / Direct collaboration before adding a management UI

**担当同士は直接仕事を進め、統括は初期配員・必要な起動・重要判断・報告の取りまとめに専念する。** 人間も親AIも通常の相談・依頼・検査・差し戻し・引き継ぎのたびに介在しなくてよい構造を目指します。これはAの画面がなくても成立させるBの研究要件です。認可された非AIプログラムによる機械的な配送は、親AIが本文を解釈・中継することとは異なります。

```text
統括AI：初期配員・必要な起動・重要判断・報告整理
          （通常の担当間通信には逐一介在しない）
調査担当 ⇄ 実装担当 ⇄ 検査担当
  └──────── 直接相談・差し戻し ────────┘
```

### 一つの作業が止まっても、残りの仕事まで止める必要はない

例えば、古い時計の記事を作る際に、当時の広告が入手できなくても、独立した特許調査・実物の観察・入手済み資料の整理は進められます。広告を必要とする記述だけ保留し、障害を解決できる方法を検討しつつ、他の仕事を継続する。資料収集が終わっただけで記事全体を完成扱いにはしません。

安全・権限・品質上の理由で全体停止が必要なら優先します。依存関係と完成条件の判定は工程管理側、通信・受領・返信・状態の記録はB側です。公開合成試験には独立枝継続・依存工程保留の例がありますが、実務での効率改善は未測定です。

### Bだけで、管理側が情報を拾えるところまで用意する / B owns the output boundary

**Bは担当間通信に加え、外部ハーネスが必要な情報を取得できるところまで提供することを完成要件とします。**

| Bが発信・保持し、認可された管理側が取得する情報（完成目標） | 例 |
| --- | --- |
| 担当・案件・工程・現在の状態 | 調査中、返信済み、保留、状態不明 |
| 担当からの相談・依頼 | 別の担当と相談したい、分析方法を確認したい |
| 障害・人間の判断・追加承認要求 | 資料が入手できない、有料資料取得の判断が必要 |
| 進捗への影響・再開条件 | 広告に依存する記述のみ保留、代替資料が必要 |
| 成果・原文・履歴・返信 | 発信者・宛先・案件・工程・世代・相関ID・時刻・理由・根拠を関連付ける |

Aが未接続でも許可内の仕事を続け、報告をB側で記録し、後から接続した管理側が認可された取得契約で回収できる設計を目指します。明示的な担当報告と観測による推定、通信状態と業務進捗、承認要求と正式承認は別です。取得・表示自体は実行許可や成果の採用を意味しません。待機・終了・正規再開を区別し、無期限稼働は保証しません。

利用者に信号生成・保存・認可済み取得・履歴/未読相関・個別返信の入口まで一から作らせることを完成とはしません。公開仕様と再現例をコーディングエージェント等に読ませ、既存の正規接続環境に組み込めることが目標です。

**English:** B's target is direct worker-to-worker consultation, handoffs, review and corrections without routine supervisor inference, plus the producer/retrieval boundary for external management. Initial activation, necessary decisions and consolidated reporting can remain with the supervisor. A trusted non-AI transport is not a parent-AI relay. If a historical advertisement cannot be obtained, independent patent research, object analysis and source organization may continue; dependent writing remains held until the acceptance conditions are met. Broader safety, authorization or quality stops take precedence. B must retain scoped state, consultation requests, blockers, approval requests, progress impact and correlated original replies for authorized consumers even if A is not connected. A worker report, inferred anomaly, transport state, approval and accepted result are distinct. The harness owns workflow decisions; B owns the signal boundary. This is the completion target, not a claim of current production readiness.

## AとBの相乗効果：必要な判断だけを人間に届ける / Combining B with a management harness

**人間が介入できることと、人間が介在し続けなければ仕事が進まないことは違います。**

```text
担当同士 ⇄ 直接相談・検査・修正・引き継ぎ
                    ↓
 B：通信・報告・状態・履歴・個別返信の接続基盤
                    ⇅ 任意接続
 A（AI COMPANY）または利用者自身のハーネス
  ├─ 案件全体・担当別の進捗と状況を観測
  ├─ 障害・相談・承認を必要な箇所だけ通知
  ├─ 独立工程の継続・完成判断を管理
  └─ 人間は通常時も障害時も任意の担当へ個別介入
```

| 区分 | 責務 |
| --- | --- |
| 旧SD / Original SD (B) | 指名通信・担当間直通・受領・返信・状態・報告の発信/保存/認可済み取得・継続性の基盤 |
| AI COMPANY (A、非公開) または既存ハーネス | 配員、工程・進捗・優先順位・品質/採否の判断、一覧、通知、個別介入 |
| 人間・統括AI | 必要な判断・方針・報告整理。通常の作業を逐一取り次がない |

Aの画面や組織制度は必須ではありません。特許調査担当から有料資料の取得承認が求められたら、該当作業だけを保留し、他の仕事は継続する。人間が望めば、障害がなくても任意の担当と直接やり取りできる。通常は全体を眺めて、必要な判断だけ行えることが完成像です。

公開対象はDotsの同じ痛点を抱え、コーディングエージェントや既存ハーネスを活用できる経験者・開発者です。Aを売るための導入前提ではなく、個人開発で得た再現可能な技術・設計知見・成功/失敗条件を還元するためにBを分離しています。世界初の通信技術や完成済み一般向け製品を主張しません。

**English:** With B alone, workers should collaborate without routine parent relay and expose their state and reports. A (the private AI COMPANY) or an adopter's own harness adds project-wide and per-worker visibility, dependency tracking, quality and acceptance policy, notifications and optional direct human intervention even during normal work. It should not have to invent B's signal producer and authorized retrieval contract. The goal is to remove compulsory human supervision, not the freedom to intervene. A's UI and organizational policy are not prerequisites. The audience is experienced Dots users and harness developers with similar problems, not consumers seeking a finished app. The release shares a reproducible component and its limitations, rather than claiming a novel messaging algorithm or competing as a commercial management platform.

## 現在地と残る課題 / Current evidence and remaining work

| 完成要件 | 現行公開版で確認できる範囲 |
| --- | --- |
| 指名依頼・受領・返信保存・状態確認 | 公開コアのローカル合成環境 |
| 外部への状態通知 | 返信保存・配送不明・作業不明のIDイベント |
| 承認の通知・判定 | 管理側が依頼発行前に登録する承認待ち/承認/拒否、別の承認権限 |
| 部分保留・独立枝継続 | 外部工程ドライバと承認試験による固定合成例 |
| 担当間直通・作業中の担当発相談/障害/進捗影響/追加承認 | 基本コアはowner送信。任意の追加stageで、明示許可した合成2席の発信・取得を再現 |
| 依頼者による認可済み正本返信本文取得・実AI接続 | 追加stageで認可済みローカル原文回収を再現。実AI接続は未搭載 |
| 実AIでの反復・継続運用 | 別の非公開環境に限定成功・失敗の報告あり。公開版での再現、連続実務は未証明 |

非公開の実担当間往復、Dots標準の担当間再開、固定の外部ドライバを用いた実AI4工程試験、公開Bの合成試験は異なる証拠です。親の途中追加指示0回や限定1件の本番成功を、公開B単体の任意の担当間会話・継続運用の完成とは扱いません。非公開の既存資産を照合し、足りない部分だけを改修し、独立検証後に公開可能な部分を還元する方針です。Aの固有UI/私用環境を強制せず、公開時期も保証しません。詳細は[組み込みガイド](INTEGRATION.md#aとbの接続境界--management-signals-and-intervention)と以下の検証記録を参照してください。

**何をもって改善とするか：** 通信の成功と成果の品質は別です。同等以上の品質で最終目的を達成できることを条件に、親の取り次ぎ・人間の催促/再指示・手戻り・不要な停止・所要時間・利用可能な資源の消費と、新たな通信/待機/保守負担を比較します。必要な推論や独立検査を削ることは目的ではありません。速度・品質・利用枠や費用の優位性は同条件比較で未証明です。

**English:** The public reference provides request/claim/reply persistence, scoped state and ID events, and pre-dispatch owner-registered approval gates in a local fixture. Fixed synthetic workflows illustrate independent work continuing while dependent work is held. Owner-only dispatch is not a general authenticated worker-originated peer interface. The unchanged base core does not expose general peer reports or canonical body retrieval. An optional local stage now demonstrates these contracts with disposable actors. Actual-agent adapters and repeated production operation remain incomplete. Separate private observations, native collaboration, fixed-driver actual-agent experiments and public synthetic tests must not be conflated. Validated, publishable improvements should be extracted from existing private assets or developed where missing; no release date is promised. Success means attaining the original goal at equal or better quality with less unnecessary human supervision, parent relay, rework and resource use, accounting for additional communication, waiting and maintenance costs. These benefits are not yet established by matched comparisons.

### 開発そのものに現れた検査・修正の循環 / A review-and-revision loop in the development itself

担当者を分ける価値は、仕事を並行できることだけではありません。実装担当の成功報告を別の検証担当がそのまま採用せず、反例を見つけて差し戻し、修正版を再検証することにもあります。

2026-12-27の非公開開発では、B単体の担当間通信・報告・正式返信取得の候補に対して、次の循環が記録されました。

```mermaid
flowchart TD
    A["実装 v1 / Implement<br/>作者試験 53/53"]
    B["独立検査 / Review<br/>合格報告だけでは採用しない<br/>反例を発見し差し戻し"]
    C["修正 v2 / Revise<br/>6反例に対処"]
    D["再検証 / Retest<br/>独立試験 36/36"]
    E["追加改修 v3 / Refine<br/>独立試験 75/75・別途2反例"]
    F["修正 v4 / Revise<br/>重点独立受入 9/9"]
    G["隔離部品 / Local stage<br/>独立66/66・実接続未確認"]
    A --> B --> C --> D --> E --> F --> G
    G -. "未解決なら検査へ / if unresolved" .-> B
```

| 段階 / Stage | 記録された結果 / Recorded result |
| --- | --- |
| v1 | 作者の合成試験53/53。別担当が反例を発見し採用保留。 / Author's synthetic tests: 53/53; reviewer counterexamples prevent acceptance. |
| v2 | 6反例を再現・修正、独立試験36/36。残る境界を追加検討。 / Six counterexamples addressed; 36/36 independent checks. |
| v3 | 固有試験75/75を独立確認。ただし別途2反例を発見。 / 75/75 independent checks; two further counterexamples found. |
| v4 | 反例への修正と通常経路を含む重点独立受入9/9。後続の公開候補stageで独立全66/66、実接続は未確認。 / 9/9 focused independent checks; subsequent optional local stage independently passed 66/66; live acceptance not established. |

**重要なのは試験数の増加ではなく、合格後も別の担当が疑い、問題を戻し、修正と再検証を続けたことです。** これは目指す仕事の進め方の具体例です。版ごとに試験集合が異なり、合計や成功率の比較はできません。非公開の隔離開発に関する運営者報告であり、原記録は非公開です。検証済み追加stageのコード・合成試験を独立して公開しますが、私有の開発過程そのものを再現するものではありません。この循環が公開Bによる担当間直接通信だけで成立したこと、親や人間の追加介在がゼロだったこと、実務品質・速度・利用枠の改善は証明していません。

The significance is the observed review/revision process, not the number of passing tests: an implementation agent's passing result did not end the work, and a separate review role returned counterexamples for correction and retesting. These are operator-reported observations of private isolated development, not independently reproducible public evidence that B itself enabled autonomous collaboration. Test sets differ by version; the counts must not be added or treated as comparable success rates. The diagram records the reported stages and a conditional review loop, not an assertion of final acceptance, zero supervisor/human intervention, live deployment, or measured efficiency gains.

## 結論：この公開版だけでできること・できないこと

**使い捨てローカルDBで、依頼→ID通知→担当受領→返信保存→保存状態を確認する通信契約を再現できます。** 旧参照14ファイルの整合、旧コア26/26、任意期限分離stage12/12の合成試験は合格。実Dotsを接続する完成アプリではありません。基本コアは返信を正本へ保存するだけですが、新しい任意追加stageでは合成2席の担当間通信・報告・認可済み正本返信本文取得を独立再現できます。実運用では利用するハーネスが正規の担当接続・実認証・工程や品質判断を供給する必要があります。実本番の限定1件は別の認可済み統合で成功後STOP/HOLD、継続接続は未完成です。

**In brief:** the local synthetic fixture demonstrates request, ID notification, claim, reply storage and state confirmation. The unchanged base fixture does not provide a requester-side canonical reply-body read API; the new optional local stage demonstrates that contract and typed peer reports. Neither ships a complete production adapter or proves repeated live integration.


### New optional stage / 新しい任意追加stage（2026-12-27）

[Peer communication, canonical reply retrieval and typed reports](optional_stages/peer_reports/README.md) separates the new locally reproducible contract from the unchanged B core. A disposable two-actor fixture exercises direct request/reply, consultation, failure, approval-needed and progress signals, independent receipt, scoped original-body retrieval and explicit managed-session renewal. Author and independent clean-directory reproduction: **66/66 tests** across 11 suites (26 baseline + 40 new), manifest 18/18; do not add these counts to the original core's tests. From the optional stage directory, run `python -B reproduce.py` (Python 3.12+, standard library). No actual AI, paid API, network, credentials or production database required. The stage is separate: do not merge it into an existing production store. Real authenticated platform connection, activation, repeated live acceptance, licensing and measured efficiency remain separate.

日本語：[担当間通信・正本返信取得・担当発報告の任意追加stage](optional_stages/peer_reports/README.md)。旧コアは変更せず、使い捨てローカル合成2席で依頼/返信・相談・障害・承認要求・進捗の信号、明示受領、認可範囲の原文回収、明示再登録を再現。作者・独立の新規ディレクトリ実行66/66、manifest18/18。追加stage内で `python -B reproduce.py`。実Dotsコネクタ・本番認証・起床・継続実務・資源削減・ライセンス許諾は別の未達関門。

### Optional offline signal view / 任意追加・オフライン信号表示

[Offline signal view](optional_stages/signal_view/README.md) is a separate, read-only projection of already received JSON into body-free signal rows. It does not fetch, authenticate, route, wake, send or approve anything. The existing authorized harness still supplies actual connection, original-body review, instructions and approval. Author and independent synthetic reproduction: 8/8 tests, plus the existing fixture rehearsal (4 input pages, 18 rows, 11 kinds, 7 repeated observations); nine additional independent view checks passed. DUPLICATE describes the projected signal only, not original-body equality or input authenticity.

日本語：[最小信号表示](optional_stages/signal_view/README.md)は、既に受信済みのJSONを本文なしの表示にする任意部品です。取得・実認証・発送・起床・承認はしません。作者・独立の合成8/8＋既存fixtureの4ページ→18行（11種類、7再読）、独立追加9/9。再読判定は表示上の同一信号であり原文の同一性や真正性は保証しません。正常時でも人間が希望する担当に追加指示できる要求は維持し、原文確認・指示・返答・正式承認は別の正規操作です。実AIへの任意介入・実接続は未証明です。

## Start here / 最初に：どちらの立場ですか？

| You are... / 利用者 | What you can do now / 現在できること |
| --- | --- |
| Using Dots only / Dotsだけを利用 | Read the examples. This repository is not a ready-to-install Dots connector or a working replacement for your current app. / 単体では実Dotsに接続できません。 |
| Building your own authorized harness / 自分のハーネスを持つ開発者 | Evaluate the independent request/receipt/state engine using the local demo and integration guide. You supply the actual authorized dispatcher, identity and orchestration. / 正規の接続・指名・工程管理は利用側。 |

```text
[Base core / 基本コア]
Request → ID notice → claim → saved reply → state / ID
基本コアは保存と状態・IDまで。依頼者の原文読取APIはない。

[Optional peer/report stage / 任意追加の通信・報告stage]
Peer messages + typed reports + authorized local original-body retrieval
ローカルの合成試験。実AIへの接続は別。

[Optional signal view / 任意追加の表示部品]
Already received JSON → body-free signals for your harness (read-only)
受信済み信号の表示のみ。指示・承認・起床なし。

Real harness / 実際の利用側:
Authorized agent connection, identity, workflow decisions, optional human
instruction/response and formal approval (separate acceptance).
```

The repository itself is an evaluation reference; **public source availability is not a grant of rights to reuse, redistribute or deploy it**. A redistribution licence has not been specified. / 公開閲覧・評価用のソースです。ライセンスの許諾条件は未指定です。

## Three communication routes (plain language)

| Route | What happens | What it proves |
| --- | --- | --- |
| Parent relay / 親経由 | Worker A → parent Dot → Worker B | The parent carries the message. |
| Native direct / Dots標準の担当間直接連絡 | Worker A → Worker B, using the available in-session collaboration mechanism | In observed active-agent tests, the parent need not relay the result; this is **not** the B engine. |
| Original SD (B) / 旧SD・独自エンジン経由 | Worker A → B's durable request/state/receipt store → Worker B via an authorized host adapter | The engine can track whether work was issued, claimed and replied to, and retain what happened. Real adapter integration is tested separately. |

**Why build B if native direct communication exists?** Direct communication is useful when the participants are available, but a work ledger that survives process changes, handles missing/ambiguous results, limits authority and preserves a trace is a separate requirement. B aims to provide that missing component, not replace all native communication. Performance of one route is not evidence for another. An orchestrator still supplies task dependencies, final-goal acceptance and the handling of unavailable workers.

日本語：①親経由は統括が逐一取り次ぐ、②Dots標準の担当間直接連絡は起きている担当同士が直接話す、③B経由は私たちが作った通信エンジンに仕事・受領・応答を記録しながら渡す。②の実測結果を③の効果と数えない。B単体は配員・案件完了を自動決定する仕組みではない。

## What is included

- [optional_stages/signal_view/](optional_stages/signal_view/README.md): optional read-only display projection for already received local signal JSON.
- [optional_stages/peer_reports/](optional_stages/peer_reports/README.md): separate local stage for peer messages, authorized canonical reply retrieval and typed reports.
- `engine/`: local queue, ID-only readiness events, receipts, reply and history persistence, bounded state and approval metadata, duplicate prevention and restart/stop handling.
- `harness/`: finite synthetic goal test (normal workflow and branch failure isolation). Its deterministic actors and goal driver are test tools, not the production agent launcher or a universal orchestrator.
- `tests/` and `STAGING_SHA256.json`: core acceptance tests and source integrity checks.
- [`stages/work_deadline/`](stages/work_deadline/README.md): optional, synthetic-only extension with separate delivery and finite work deadlines; the original engine and its 14-file integrity set remain unchanged.

Optional activity measurement, utilization tuning and a full management dashboard remain independent add-ons, not included or required by this release. The optional signal view is a small, read-only projection, not a usage meter or dashboard.

**Requester-side read boundary / 返信を読む契約:** `Direct.reply(...)` persists a reply. `Direct.observation(...)` and `Direct.status(...)` expose state, and the fixture event stream exposes request/reply event IDs, not the committed reply body. The unchanged base API does not fetch the canonical reply body for the requester. The optional peer/report stage already provides a local requester-side retrieval contract; a real harness must authenticate actual participants, bind the authorized storage to that contract, and apply its acceptance rules. For example, [`goal_driver.py` lines 33–35 and 46–59](harness/goal_driver.py#L33-L59) query disposable fixture records directly to validate the test outcome. The local example uses the worker's own computed result and saved-state response, not a demonstrated authorized owner-side reply-body retrieval. These are fixture verification, not an integration recipe or authorization mechanism. The single authorized production observation used a separate private integration; repeated connection is still unproved.

## Try it and integrate it

[Offline signal view / 受信済み信号の表示](optional_stages/signal_view/README.md) — read-only JSON projection for a generic harness, independent of live connections.

[Concrete existing-harness example / 既存ハーネスへの具体例](PEER_REPORTS_INTEGRATION.md) — five focused synthetic tests showing direct request/reply, explicit receipt, typed reports, no automatic approval and canonical body retrieval.

If you already have an authorized agent harness, [the integration guide](INTEGRATION.md) explains where B fits, the exact request/claim/reply interface and how eligible downstream work can continue. The [runnable local example](examples/local_harness_example.py) demonstrates one request end to end with disposable synthetic credentials, without installing anything or calling an AI service. This is not an actual Dots connector.

日本語：[既存ハーネスへの組み込み方](INTEGRATION.md) と [1件の受け渡し実行例](examples/local_harness_example.py)。Bの受領・応答・状態が何に役立つか、どこに自前の接続が必要かを示します。

## Reproduce
Use Python 3.12+ with standard-library SQLite and a writable temporary directory. From the repository root run:

```sh
python -B reproduce.py
```

No additional pip packages, Linux machine or separate app are required. Its local output field `published:false` describes that synthetic run, not the visibility of this public source repository. The local runner verifies source hashes and executes 26 core tests, a normal four-stage synthetic workflow, and two intentional branch-failure tests (2/4 completed with the dependent final step held). It does not connect to an actual platform or use production data. All examples use disposable synthetic fixtures. Do not use real credentials, existing databases or bypass platform permissions.

### Optional deadline stage / 追加評価ステージ（任意）

```sh
python -B -m unittest discover -s stages/work_deadline -p test_work_deadline.py -v
```

For a fixed independently tested source version, use a fresh evaluation directory and check out the historical stage release:

```sh
git checkout --detach ed908003c90b7471a61cdd9bf6256f39b80708dc
python -B -c "import pathlib,json,hashlib; p=pathlib.Path('stages/work_deadline'); m=json.loads((p/'STAGE_SHA256.json').read_text(encoding='utf-8')); assert all(hashlib.sha256((p/k).read_bytes()).hexdigest().upper()==v for k,v in m.items()); print('stage integrity OK:',len(m))"
```

This verifies the manifest version accompanying the checked-out commit. The earlier freeze remains in Git history; newer documentation-only revisions have their own manifest.

The additional stage was accepted for synthetic evaluation: 12/12 tests independently verified, with the unchanged core 26/26, normal workflow 4/4, and each intentional fault workflow 2/4 as expected. It proves a **logical-clock** example with delivery expiry at 30 seconds, claim at 4 seconds, and saved reply at 32 seconds under an explicit finite work deadline. It does not reproduce a real 32-second Dots interaction or grant production access. The fixture work deadline is capped at 90 seconds and, on guarded requests, cannot outlive the approved window. Late unclaimed delivery, expired work, STOP, ambiguous delivery, stale authority and unresolved restart remain refused. Read the [stage guide](stages/work_deadline/README.md) before trying it.

日本語：旧公開コアを変えず、配達期限と作業期限を分離する任意の合成評価ステージを追加しました。新12/12・旧26/26を独立検収。4秒で受領し32秒時点で保存する論理時計の合成試験であり、実AIの32秒実測や本番接続そのものの再現ではありません。

For practical failure diagnosis and GPT-assisted integration, see [Troubleshooting / 組み込みでつまずいたら](TROUBLESHOOTING.md).

画面が開くこととB通信が動くことは別です。送信・停止が無効、表示が古い、返信が見えないときは、[利用者向けの状態切り分け](TROUBLESHOOTING.md#6-user-facing-check--利用者が確認すること)を確認してください。表示される状態は各ハーネスの実装に依存します。

A reachable screen does not establish live B communication. If actions are disabled, the display is stale or a reply is missing, see [user-facing checks](TROUBLESHOOTING.md#6-user-facing-check--利用者が確認すること). Available indicators depend on your harness.

## Observed actual-agent experiments (reported evidence, not reproduced by the public tests)

The following are anonymized operator-reported observations from 2026-12-26 to 2026-12-27; raw operational logs and independent third-party real-agent reproductions have not been published. The public `reproduce.py` runs **synthetic** tests; it cannot independently reproduce these actual ChatGPT Dots agent experiments. Actual Dots integration and the operator's authorization remain separate prerequisites. No platform identity or cold-wake guarantee is implied.

| Observation | Result | Qualification |
| --- | --- | --- |
| Earlier isolated workflow, two actual subagents | 4/4 stages completed; parent mid-work instructions 0; resends 0 | Fixed test workflow, already-started participants; initial parent invocation was required. |
| Isolated actual-agent restart workflow, 20:07 JST | 4/4 stages, 4/4 replies and receipts; parent mid-work instructions 0; resends 0; saved receipt 1→1 through explicit host close/reopen in a different process | Before the approval extension; two actual participants, synthetic test tasks/stores, fixed dependency driver. Earlier failed run 2/4 retained; no physical termination or authenticated platform identity proven. |
| Same restart workflow, ACK → actual reply event | 18.680, 11.117, 13.047, 22.006 seconds; mean 16.21 seconds | Includes agent answer time; not pure network speed or cold-wake latency. |
| Isolated actual-agent single-request integration, 21:59 JST | 1/1 successful after a separate failed attempt (1/2 across both attempts), receipt3 and one saved reply; mid-work parent instructions 0 | Scoped fixture, ordinary follow-up plus authorized local execution; no existing production seats. |
| Earlier independent core before approval extension | 19/19 synthetic tests | This is not an actual-agent result. Current public core has 26 synthetic unit/history/restart/approval tests plus fixed goal tests. |
| Later limited local operator pilot, 23:33 JST | Request delivered to B, actual actor TCP connection timed out; 0/1 saved, held and stopped | No resends; no old roster or production changes. |
| Later actual archival QA pilot, 23:46 JST | Actual actor claimed in 4 seconds and generated the correct answer, but 0/1 canonical saved replies at 30-second deadline; held/stopped. Ordinary app route answered correctly in 6 seconds in a nearby, overlapping one-question trial. | Different route/time boundaries, model equivalence and full production comparison unproved; 30 seconds was a timeout, **not** task completion. No speedup claim. This exposes a need to separate delivery and actual work deadlines. |
| Later isolated actual archival QA pilot, 2026-12-27 00:23 JST | 1/1 saved canonical reply; delivery → claim 4 s; delivery → committed reply 32 s (28 s after claim); 3 receipts; STOP/cleanup verified; no resend or parent body relay | Separate delivery/work deadlines were exercised in a **different private, authorized reference integration**; the unchanged published core's single maximum 30-second deadline cannot reproduce a 32-second saved reply; the optional public stage above reproduces only the contract in a logical-clock fixture. Normal Dots route answered the same question in about 6 s in a nearby, overlapping trial; not a matched production benchmark. No speedup claim. The prior attempt did not dispatch any work owing to a closed terminal input, and is retained as a failure of operator setup. |
| Limited production web-interface integration, 2026-12-27 01:13 JST | 1/1 real archival QA received and canonically saved; owner send → visible committed reply 26.676 s; acknowledgement 0.168 s. B DELIVERED and CLAIMED were recorded in the same integer second, REPLY_COMMITTED +25 s; actual actor claim received → reply completion 24.057 s; 3 causal receipts; STOP and capability cleanup; no resend. Existing app health and seven deployed source files checked; existing scopes and pending work retained. | Private authenticated one-request integration, not this public adapter. The ordinary parent-mediated comparator also answered correctly, first clock 16:13:19 UTC → answer 16:13:25 UTC (about 6 s); it started approximately 10.657 s later and parent formal-save/visibility occurred asynchronously. The boundaries and conditions are not equivalent, so no speed advantage or repeated-operation claim. The B path was deliberately stopped after success and remains on HOLD pending authorized continuation; the prior success stays recorded. |

These observations demonstrate a bounded ability for actual running subagents to handle a fixed workflow in isolated, authorized tests, including a normal host restart. They do not establish successful cold wake, permanent native identity, deployed third-party usability, full or repeated production integration, long jobs, or lower token/quota consumption. The public tests and these observations have different scopes and must not be added together as a single acceptance count.

日本語：実AI2名・隔離の4工程4/4と、再起動前後で受領記録1→1、親の途中指示0等は限定条件の観測です。後続の実資料1件では受領4秒に成功しましたが30秒の期限内に正式返信を保存できず、失敗を残しています。2026-12-27 00:23 JSTには、別の非公開・明示認可済み隔離統合で新規1件が正式保存1/1、受領4秒、保存32秒、受領から保存28秒、receipt3、STOP・終了処理確認、再送・親本文取次0を記録しました。通常Dotsの約6秒とB32秒は開始・終了境界と条件が異なり、高速化は未証明です。公開旧コアの30秒制約、公開追加stageの論理時計による合成例、この非公開実AI実測、本番受入を区別しています。

### What the single live timing actually tells us / 実測一件から言えること

The 26.676-second production observation was decomposed using the recorded UTC display timestamps (cross-observer clock alignment is not established). The owner-side monotonic interval was separately 26.672 seconds.

| Observed interval | Seconds |
|---|---:|
| Owner accepted send → ACK | 0.168 |
| ACK → actor received claim | 1.566 |
| Claim receive → source-read submission | 3.166 |
| Source read | 0.447 |
| Source available → reply tool submission | 5.354 |
| Reply tool submission → return | 15.090 |
| Reply tool return → owner-visible save | 0.885 |

The reply command's separately reported internal duration was approximately 0.419 seconds. The remaining approximately 14.671 seconds of the outer reply interval cannot be attributed to model reasoning, permission prompts, process startup or transport from the available records. The ordinary parent-mediated answer's approximately six seconds used a different start/end boundary. A fair future comparison must start at the same owner acceptance boundary, before route-specific setup, and end at verified canonical result storage under the same task, source, model/settings, readiness, quality and deadline; visible delivery is a separate endpoint. Keep failures and deadline misses in the denominator. No speedup, slowdown or token-saving claim is made from these unmatched observations.

日本語：本番26.676秒のうち、返信操作全体15.090秒、内部コマンド0.419秒。差の約14.671秒は原因未分類で、AIの思考や承認待ちとは断定できません。原本取得は0.447秒でした。通常約6秒と比較するには、両方とも利用者の依頼受理（配員・準備前）から正式な結果保存まで、同じ資料・品質判定・条件で計測する必要があります。画面表示は別の計測点。失敗も分母に残し、未比較を高速化と宣言しません。

### Subsequent integration conformance (private, synthetic only) / 後続の接続部品検証

On 2026-12-27 the separate private harness integration reached a candidate for a limited live acceptance test. Independent synthetic checks: 43 HTTP tests, 10 targeted protocol tests and 10 desktop/mobile-width browser checks, all passed. Two consecutive disposable worker-process jobs used the same owner interface, with committed replies, STOP, history and temporary-capability cleanup. Negative checks preserved the prior history and refused stale registrations, ambiguous partial cleanup and changed source evidence. These are **not** two actual Dots jobs, not tests included in this public repository, and not evidence that production authorization, cold wake or throughput has been solved. The previous one-request live observation remains the only successful production acceptance recorded above. The subsequent private live attempt below failed before dispatch; a matched comparison is still not established.

日本語：別の非公開接続部品について、合成HTTP43・重点10・PC/スマホ画面10の独立確認に合格し、同じ利用者画面で合成2件の返信保存・停止・履歴・一時権限回収を再現しました。これは公開B単体の追加機能でも、実AI連続2件でもありません。実際の発行者・担当者・権限・起動の受入と、通常経路との同条件比較は未完了です。


### Subsequent limited live attempt, 2026-12-27 07:38 JST / 後続本番試行

The later private harness update was deployed with its existing authorized web interface and prior records preserved. A new actual archival question was attempted: official participant challenge response observed, but no signed ready state was established; **0/1 dispatched, 0/1 received, 0/1 saved**. The connector's approval reference included punctuation accepted by the upstream registration but rejected by the downstream identifier contract. An upstream enrollment record existed, but no downstream job store or actor access was created. This requires validation before enrollment and explicit handling of partially initialized states; it must not be represented as a downstream STOP or automatically resent. This is a private integration defect, not a new failing test of the unchanged public core. The ordinary parent-mediated comparator answered the same archival question correctly (independent rubric 1/1; self-reported work 38 seconds); start, save boundary, and failure conditions differed. No timing ratio or speedup claim. Existing production web interface remained healthy; continuous two-job acceptance is not established.

日本語：後続の非公開接続版を実画面へ反映した後、新規実資料案件1件を試みました。担当の応答確認は成立したものの、上流で許容された承認識別子が下流の形式制限に抵触し、正式準備が成立せず、送信・受領・保存は各0/1でした。実際には下流DBが作られていないため下流STOPとは扱わず、登録前検証と部分初期化の回収を別課題にします。通常経路の同一設問は独立採点1/1合格（担当自己報告38秒）、開始・保存境界不一致で速度比較不能。公開コアの試験と混同しません。

## Limits of the published core (current version) / 公開版の制約

- The unchanged base `engine/direct_core.py` has a single TTL of 1–30 seconds from send; a claim lease is also bounded by that expiry. Independent delivery/work deadlines are **not included in that core**. The optional [`stages/work_deadline/`](stages/work_deadline/README.md) is a separate synthetic-only contract extension, not the private actual-agent integration or a default replacement. The 32-second actual observed reply is not reproducible with the base core as-is.
- In the unchanged base core, request and reply bodies are at most 4,000 characters; request IDs are 2–80 characters (`A–Z`, `a–z`, digits, `_`, `-`). The same logical seat/generation can have at most one ACTIVE request; eligible pending work is FIFO.
- STOP is a logical state/control, not proof of physical AI termination. Unknown or held work is not silently retried or released; the reference does not expose a general production HOLD-resolution workflow.
- A supported host must supply authorization, trusted time, durable atomic storage and actual delivery/worker execution. The fixture host is not safe as a drop-in production authentication or launcher.

日本語：変更していない公開旧コアの送信から返信までの共通上限は30秒。後続の非公開実験用統合版では配達期限と作業期限を分離して32秒の返信を保存しました。新規の任意stageは期限分離の契約だけを使い捨て合成環境で評価できます。実運用には正規host認可・信頼時刻・実workerの紐付けと配送・正本保存の実証が別途必要で、公開stageでそれらを代用しません。

日本語：12月27日01:13、既存のWeb画面から独自B経由で実担当1件を正規受領・正式保存し、owner送信→表示26.676秒、ACK0.168秒。B整数秒記録では配達と受領が同一秒、正式返信保存は+25秒、担当自身の受領→返信完了24.057秒。既存データと未返信を保全し、STOP・期限付きアクセス削除を確認しました。通常の親仲介対照も同じ資料質問に正答（本人初回時計16:13:19 UTC→回答16:13:25 UTC、約6秒）しましたが開始差約10.657秒、親正式保存は非同期で同じ終了境界ではないため高速化は未証明です。本番の明示認可1件は成功、その後BをSTOPしHOLD。成功履歴を保持し、継続稼働や本番全面接続は未証明です。公開ソースだけで実際の接続が完結するわけではありません。

## Logical seat continuity / 論理担当の継続

**論理席IDと実担当本人性は別です。** 席ID・人数・役割は利用側の設定で、6席や特定の役割、単一SQLiteファイルはBの必須条件ではありません。公開合成fixtureは比較可能な2者の例を用い、同一論理席の正式記録と現在登録の明示更新を検証します。受付先や保存元が変わる場合の履歴継続、本人確認・正式交代、任意人数の実登録は正規adapterで別途検証が必要です。

A logical seat ID does not establish the identity of an actual agent. Seat names, roster size, role labels and physical storage are harness choices, not a fixed six-seat requirement. The published local fixture evaluates a bounded pair, persisted records and explicit current-scope renewal. Continuity across actual endpoints or storage providers, real participant identity and authorized replacement require separate adapter acceptance; a reused ID alone is not proof.

## Scope
Bounded isolated actual-agent and single-request production observations are separate from these reproducible synthetic tests. This reference does not prove cold wake, fixed-person identity, full or repeated production integration, long-running operation, physical termination or actual token/quota reduction.

## 日本語
この公開版は通信・受領・応答・履歴・承認・再起動／停止の独立参照エンジンと、担当間通信・正本返信取得・担当発報告の任意合成stageに限定します。利用量計測・効率評価・包括的管理画面は別部品です。任意追加の最小信号表示は受信済みJSONの読み取り専用変換で、実接続や操作を担いません。再現試験と実AIの本番接続は別です。
