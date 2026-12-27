# Dots Direct B — independent reference

Unofficial personal-development reference; not an OpenAI product or endorsed by a platform. Evaluation source, not a production authentication or agent-launcher implementation. No public redistribution licence has been specified.

## なぜ作ったのか：GPTの利用枠不足から、Dotsの親依存へ / Why this exists: from GPT usage constraints to the Dots parent bottleneck

**DOTS DIRECTは、一般的なAIチーム管理ツールを新しく作るために始まったのではありません。使い続けたいGPTの利用枠が足りなくなり、その代わりとして使い始めたDotsでも、期待する品質で仕事を最後まで進められなかったことが出発点です。**

1. **GPTを主力にしていた。** 開発者は時計の研究、資料調査、記事制作、プログラムの内製など、継続的で複雑な仕事をChatGPTに任せてきました。
2. **従来の使い方を続けられなくなった。** 開発者の利用経験では、チャットとWorkの統合以降、調査・実行・検証を重ねると利用枠が短時間で尽き、十分な仕事量を確保できないことが問題になりました。
3. **Dotsを活用するようになった。** 複数の担当AIへ仕事を委任できるDotsを使い、既存の契約と利用可能な資源の範囲で研究・開発を継続したいと考えました。新たな有料APIや別のAIサービスへの全面移行を前提としたいわけではありません。
4. **しかし、今度は親Dotが障害になった。** 開発者の実務では、従来GPTに期待していた品質に届かない成果、親による指示の解釈違い、調査漏れ、誤った完了判断、途中の指示待ちが発生しました。担当者が仕事を進められる場合でも親の判断を待つことがあり、人間が再調査・修正・催促・伝言を行う必要が生じました。
5. **だからDotsを使い続けられるように改善したい。** 親を毎回の伝言係にせず、担当同士が直接相談・検査・修正し、進められる仕事を継続する。統括は必要な判断と報告整理を担い、人間は必要な時だけ介入する。このための通信・状態・報告の基盤がDOTS DIRECTです。

これはGPT/Dotsの利用上の具体的な痛点に対するペインキラーであり、Dotsを置き換える新しいAIサービスや一般的なマルチエージェント製品を作ることが第一目的ではありません。技術の選択はその目的から逆算します。既存のハーネスが使えるなら再利用し、Dotsの正規の担当接続、現在の利用条件、必要な品質と継続性を満たせるかを比較します。類似する通信・工程管理機能があるだけでは、この利用環境での問題が解決したことにはなりません。

上記は開発者の実体験と設計動機です。ChatGPT/Work/Dotsの内部利用枠やトークン配分について公式な共用・独立を断定するものではなく、特定モデルの品質差を同条件で測定した結論でもありません。利用制限を回避することは目的ではなく、許可された利用範囲で不要な取り次ぎ・手戻りを減らすことが目標です。

| Dotsで困ったこと | なぜ問題なのか |
| --- | --- |
| 指定したサブエージェント本人に直接話しかけにくい | 細かい追加指示や質問も親の判断・取り次ぎに依存し、原意が変わることがある。 |
| 担当の回答や作業内容が見えにくい | 親の要約だけでは、何を確認し、何を見落としたか判断できない。 |
| 一部の作業でつまずくと、案件全体が止まってしまう | 親が途中で指示待ちになったり、ある作業が進められなくなったりすると、問題のない別の作業まで止まることがある。人間が残りの仕事を確認し、進め直すよう指示しなければならない。 |
| 親の判断・成果品質が期待に届かない場合がある | 開発者自身が調査漏れや誤った完了判断を発見し、再調査・修正・検査を指示し直す必要がある。 |
| 担当間の相談・引き継ぎが円滑に続かない | 稼働中の直接連絡が可能な場合もあるが、担当の状態や利用可能な正規機能に依存する。人間や親の追加手番が必要になることがある。 |
| 毎回の起動・催促・取り次ぎに負担がある | 研究そのものではなく、AIを動かし続ける管理に人間の時間と限られた利用枠を使ってしまう。 |

### 一つの作業が止まっても、残りの仕事まで止める必要はない

例えば、古い時計について資料を調査し、記事を完成させる仕事を依頼したとします。途中で当時の広告が入手できなくなったとしても、特許の調査、実物の観察、すでに入手した資料の整理などは、その広告がなくても進められる場合があります。

従来の利用環境では、こうした場面で親Dotが追加指示を待つ状態になり、残りの仕事も止まってしまうことがありました。また、資料の収集だけを終えて、記事の完成という当初の目的まで進まずに案件を完了扱いすることも問題でした。利用者が毎回、何が残っているのか、どの仕事なら進められるのかを判断して指示し直す必要があります。

そこで目指すのは、次のような進め方です。

```text
目的：根拠のある記事を完成させる
  ├─ 当時の広告を調べる     → 入手できず保留
  ├─ 特許を調べる           → 継続
  ├─ 実物を確認する         → 継続
  └─ 入手済み資料を整理する → 継続

広告を必要とする記述だけは保留。
独立した仕事は進め、必要な情報がそろったら
残りの工程へ進む。完成条件を満たすまで案件は未完了。
```

**止めるべきなのは、問題が起きた作業と、その結果を必要とする作業だけです。** 他の仕事は進め、必要な判断や解決できない障害だけを人間に伝えます。人間の追加指示を待ってすべての作業が止まる時間を減らすことが狙いです。ただし、安全・権限・品質上の理由で全体の停止が必要な場合は、その停止を優先します。

これは工程の依存関係を説明する模式例です。どの工程を進めるかは利用側の工程管理が判断し、Bは依頼・受領・返信・保留などの状態を正確に伝える基盤を提供します。公開版の正常・障害系の合成試験では、独立工程の継続と、必要な結果が不足した最終工程の保留を検証しています。実務での時間短縮は未測定です。

**目標は、人間が介入できる自由を残しながら、人間が介在し続けなければならない状態を減らすことです。** 担当本人への原文指示、担当間の直接連携、独立検査と差し戻し、最終目的までの継続、必要な場面での人間の判断を組み合わせたい。単にAIの人数を増やすことや、応答時間だけを短縮することが目的ではありません。

**The pain that started this project is specific to the developer's use of ChatGPT and Dots.** ChatGPT had been the primary tool for sustained research, writing and software development. In the developer's experience, following the integration of chat and Work, available usage capacity ran out quickly during repeated research, execution and verification. Dots offered delegated work through subagents within the developer's existing subscription and available resources, so it became an alternative for continuing that work. But the developer then encountered a different bottleneck: the parent Dot's interpretation, decisions, incomplete results, premature completion and waits for further instructions could materially degrade the practical quality and continuity of the work. The user had to repeatedly correct, relay, supervise and restart tasks.

The aim is therefore to make Dots more useful in the existing environment, rather than to invent another general multi-agent framework or replace Dots. Workers should collaborate and check each other's work directly while the supervisor focuses on necessary decisions and consolidated reporting. Existing frameworks are relevant if they can actually solve the same Dots-specific access, quality, continuity and resource constraints; similarity in orchestration features alone does not establish that. These are reported user experiences and design motivations, not verified claims about platform-wide quota accounting, controlled model-quality comparisons, or permission to bypass service limits.

For example, if a historical advertisement cannot be obtained, independent patent research, physical-object analysis and organization of already available sources can continue. Only the blocked task and work that requires its result should be held, unless safety, authorization or quality requires a broader stop. A project remains incomplete until its original acceptance conditions are met. The consuming orchestrator determines dependencies and eligible work; B records requests, receipts, replies and states. The public synthetic tests demonstrate this distinction, not a measured improvement in real-world efficiency.

The objective is to retain the user's ability to intervene while reducing the need for constant intervention: specialists should receive the intended request, coordinate and check each other's work, and continue toward the original goal under an appropriate acceptance policy. Time, cost, quality and usage capacity all matter; improvements in these measures have not yet been established by matched benchmarks.

## その課題から、なぜBが生まれたのか / From the problem to the component

最初の問いは、親に毎回取り次がせずに担当本人とやり取りできないか、というものでした。そこから、通信と仕事の記録を分離し、担当の待機・終了・正規再開を区別し、受領した仕事と完了した仕事を取り違えない設計へ発展しました。さらに、不要な起動や管理を減らす研究、担当間での検査・修正を継続する組織運営の研究につながりました。これらは研究全体の方向性であり、この公開版がすべてを実装済みという意味ではありません。

| 区分 | 責務 |
| --- | --- |
| AI COMPANY (A) | 個人用の組織・配員・進捗・品質管理・判断・介入の環境。非公開。 |
| DOTS DIRECT (B) | 指定担当への通信、依頼・受領・返信・状態・履歴の管理を支える独立部品。このリポジトリはその評価用参照実装。 |
| 利用者の既存ハーネス | 正規の担当接続、認可された返信取得、配員、工程依存関係、成果の採否を担当。Aを導入する必要はない。 |

直接通信は手段です。人間による伝言・催促・修正仲介を減らし、既存のAIをより使いやすくすることが目的です。B単体が親の判断能力を高めたり、案件を自律的に完了させたりするわけではありません。工程管理や独立検査と組み合わせるための部品です。

公開の主な対象は、すでにDotsや複数AIを活用し、コーディングエージェントや既存ハーネスを使える人、同じ問題を自分の環境で解決したい開発者です。開発者の個人用UIや組織制度を押し付けず、再現可能な部分、設計上の知見、成功条件と失敗条件を共有することを目指します。既存の通信・ワークフロー技術の新規発明や世界初を主張するものではありません。

B is the independent communication and state component of a broader effort to improve Dots in the developer's own environment. The private AI COMPANY (A) handles organizational policy, staffing, progress, inspection and intervention; an adopter may use their own authorized harness instead. B does not itself make the parent smarter, determine final task completion or provide a complete production Dots adapter. Its intended audience is experienced AI users and harness developers who encounter similar problems and want to evaluate or adapt the relevant component without adopting an entire private application. Sharing a reproducible reference and its limitations is the goal, not claiming to have invented messaging or workflow management.

## B単品で何を変えるのか / Direct collaboration before adding a management UI

**Bの第一の目的は、担当者同士が統括AIに毎回取り次がせずに相談・依頼・引き継ぎ・検査・修正を進められるようにすることです。** 統括AIは必要な初期配員・起動、重要な判断、成果や状況の取りまとめを担当し、通常の通信のたびに推論して指示を出す伝言係にはしません。これはAの画面を接続して初めて成立する機能ではなく、DOTS DIRECTの独立した研究要件です。

```text
統括AI：初期配員・必要な起動・重要判断・報告整理
          （通常の担当間通信には逐一介在しない）
調査担当 ⇄ 実装担当 ⇄ 検査担当
  └──────── 直接相談・差し戻し ────────┘

Aまたは利用者のハーネスを追加：
  全体進捗・各担当の状況を観測
  人間は通常時は見守り、必要な判断を行う
  障害の有無にかかわらず、介入したい担当には
  許可された範囲で個別に指示・返信できる
```

現時点の区別：別の非公開環境では、実担当同士の親本文中継なしの往復や、既存のDots協働機能を使った担当間の再開が限定条件で観測されています。後述の実AI4工程試験は、固定の外部工程ドライバを用いた実験で、親の途中追加指示が不要だったという結果です。これらは公開Bエンジンだけで任意の担当間会話・自律的な配員・継続運用が完成していることを意味しません。

公開Bには依頼・受領・返信保存・状態・イベントの土台がありますが、現行ローカル参照ホストの送信はowner権限です。担当本人を発信者として認証し、相手を指定して相談や依頼を発行し、返信を相関・取得する汎用の担当間接続契約は公開版単体では未完成です。利用側の正規ハーネスが権限・宛先・工程条件を確認して依頼を発行することは、統括AIや人間が毎回本文を読んで取り次ぐこととは異なります。既存の正規接続を再利用し、不足を非公開側で検証した上で、公開可能な共通部分を還元する方針です。

B's primary objective is direct collaboration between workers: routine consultation, handoffs, review and corrections should not require the supervising AI to interpret and relay each message. The supervisor can perform initial staffing/activation, exceptional decisions and report consolidation. The intended worker-to-worker capability does not depend on A's UI. Adding A or an adopter's own harness gives the user an overview of project and individual progress and the option to intervene directly with a chosen worker, including during otherwise normal work. The user should not have to provide routine instructions for work to continue.

Limited private observations of native worker-to-worker communication and resumption are distinct from the fixed-driver actual-agent workflow tests and from the public synthetic engine. The public fixture's send operation requires owner authorization; it does not expose a general authenticated worker-originated peer messaging and reply-reading interface. A trusted harness can dispatch under authorized policy without a new parent AI inference or a human click on each handoff. Actual worker-originated connections, authorized reply retrieval, and sustained operation remain development and acceptance boundaries.

## AとBの相乗効果：必要な判断だけを人間に届ける / Combining B with a management harness

**人間が介入できることと、人間が介在し続けなければ仕事が進まないことは違います。** この違いを解消するため、組織・工程・判断を管理するAと、担当者への通信・記録・状態を支えるBを分離しました。

例えば、複数の担当が研究を進めている途中で、広告調査担当は資料が見つからず、特許調査担当は有料資料の取得について承認を求め、別の担当は分析方法について相談したいとします。問題のない仕事はそのまま進め、必要な箇所だけを人間に知らせます。人間は該当担当に直接指示や回答を返し、担当は必要な条件が整ったら再開します。全体の完成条件を満たすまでは案件を完了扱いしません。

```text
担当本人 → 障害・相談・承認要求・進捗の報告
                         ↓
                 通信・状態の接続基盤 B
                         ↓
       A（AI COMPANY）または利用者自身のハーネス
            ├─ 問題と影響範囲を担当・工程別に表示
            ├─ 必要な判断だけ人間に提示
            └─ 依存しない仕事は継続
                         ↓
       人間の回答・指示を該当担当へ返す
```

この図は目標とする接続構造です。**Aの専用UIや組織制度を導入しなくても、自分のハーネスに必要な機能を接続できる設計**を目指しています。Bは画面や配員・進捗率の算出・工程の採否を決める製品ではなく、管理側がそれらを実装するための交換可能な通信部品です。

### Bだけで、管理側が情報を拾えるところまで用意する / B owns the output boundary

**Bの完成条件には、担当同士の直接連携だけでなく、Aや第三者のハーネスが必要な情報を取得できる共通の出力・取得契約まで含みます。** Aが未接続でも、担当の通信や許可された作業は継続し、必要な報告・状態・相談要求をB側で記録し、認可された管理側が後から接続して取得できる構造を目指します。管理画面がないことと、情報が出力されていないことは別です。

例えば、担当が「資料が見つからずこの工程は保留」「別の担当と相談したい」「人間の判断が必要」「障害により後続工程に影響がある」と報告した場合、その発信者・宛先または判断先・案件・工程・理由・影響・状態を関連付けて保持し、利用側が取得できるようにします。担当本人の明示的な要求と、観測から推定された異常は区別します。報告の取得や画面表示は承認・受領・実行許可を意味しません。

```text
B単体：担当間の直接通信 ＋ 報告・状態・要求の出力/保持
                     ↓ 認可された取得・接続
A または既存ハーネス：一覧・通知・進捗・依存関係・判断・個別介入
                     ↓ 必要な場合だけ
人間：全体を観測し、任意の担当へ指示・回答
```

BにA専用の画面、組織制度、進捗率計算や工程判断を組み込む必要はありません。既存ハーネスを持つ利用者は、公開する接続仕様と再現例をコーディングエージェント等に読み込ませ、自分の正規接続環境へ組み込める形を目指します。発信・保存・認可済み取得・履歴/未読相関・個別返信の接続点はB側の提供責務であり、利用者に信号の生成方法を一から作らせることを完成条件とはしません。Aはそれをどう表示し、判断し、次工程へつなげるかを担当します。

**現行公開版との区別：** 現在も通信状態、返信保存・配送不明・作業不明のIDイベント、依頼発行前の承認要求・承認・拒否とそのメタデータを、ローカル参照ホストの認可済みイベント取得で拾えます。一方、作業中の担当本人が発する相談・障害理由・追加承認要求・進捗影響などを網羅する汎用の発信/取得契約、依頼者による正本返信本文取得、実AI接続は未完成です。これらはBの完成要件として、不足を非公開実装で照合・改修し、検証済みの公開可能な部分を還元する対象です。通信不明を業務障害と断定せず、未取得の状態は不明とします。現在の公開コードを読み込ませるだけですべてが動くという保証ではありません。

**B must own the producer and retrieval boundary, not merely expect a management harness to invent it.** Even without A connected, authorized worker collaboration and work should continue where possible, with scoped reports, state and requests retained for authorized consumers. The intended contract covers explicit requests for peer consultation or human decisions, blockers, progress impact, and correlated replies, distinguishing worker reports from inferred anomalies. An adopter's harness consumes these signals and supplies its own display, notification, dependency and decision policies; A is not required. Published interfaces and reproducible examples should enable a coding agent to integrate the component into an existing authorized environment. The current public fixture already exposes communication state, ID events and pre-dispatch approval metadata; the general worker-originated signal/retrieval contract, authorized reply-body retrieval and actual-agent adapter remain incomplete. These are B-side development and acceptance targets, not claims that the current public source already provides all of them.

| 利用者が必要とする接続 | 現行公開版の範囲 |
| --- | --- |
| 指定担当への依頼・受領・返信保存・状態確認 | 公開コアに実装済み（ローカル合成環境） |
| 返信保存・配送不明・作業不明の通知 | ローカル参照ホストにIDイベントあり |
| 承認待ち・承認・拒否の通知 | ローカル参照ホストに実装済み。管理側が依頼発行前に登録し、別の承認権限で判定する |
| 一部工程の保留と独立工程の継続 | 公開の外部工程ドライバ・承認試験に合成例あり。工程判断は利用側 |
| 作業中の担当本人からの相談・障害理由・追加承認要求・進捗への影響の通知 | 汎用の担当発イベント契約は公開版に未搭載 |
| 依頼者による認可済み返信本文取得・実担当との接続 | 公開版単体には未搭載。利用側の正規接続・読取契約が必要 |

**すでに通信・状態・承認の接続の土台はあります。** ただし、上の目標を実用として完結するためには、担当発の業務報告、認可済み返信本文取得、実AI接続などの不足部分を整備する必要があります。非公開で実装済みの機能がある場合は公開版の不足と区別し、まだないものは改修し、独立検証後に公開可能な部分を還元する方針です。現時点で将来の実装や公開時期を保証するものではありません。詳しくは[組み込みガイドの接続境界](INTEGRATION.md#aとbの接続境界--management-signals-and-intervention)を参照してください。

The goal is to let users intervene without having to supervise every step. A (AI COMPANY) or an adopter's own management harness should receive individual workers' blocker, consultation, approval and progress reports, display the affected work, request only necessary human decisions, and continue independent tasks. Replies and instructions should go back to the relevant worker. Project completion remains subject to its original acceptance conditions. A's UI and organizational policy are optional; B is the reusable communication and state foundation.

The public reference already implements request/claim/reply persistence and state, scoped ID-event retrieval and pre-dispatch owner-registered approval gates in the local fixture. The synthetic workflow and approval tests demonstrate independent work continuing while another branch is held. General worker-originated in-flight business signals, authorized requester-side canonical reply retrieval and a complete actual-agent adapter are not included. These are integration boundaries and development targets, not claims of finished features. Where possible, validated improvements from the private development will be separated and returned to the public reference without importing A's private UI or environment. Release depends on verification and suitability for publication.

## 結論：この公開版だけでできること・できないこと

**使い捨てローカルDBで、依頼→ID通知→担当受領→返信保存→保存状態を確認する通信契約を再現できます。** 旧参照14ファイルの整合、旧コア26/26、任意期限分離stage12/12の合成試験は合格。実Dotsを接続する完成アプリではありません。現行公開APIは返信を正本へ保存しますが、依頼側がその返信本文を正式認可で取得するAPIは未搭載です。利用するハーネスが、正規の担当接続に加えて正本返信本文の認可済み読取契約を供給し、取得・相関・品質確認後に次工程へ進める必要があります。実本番の限定1件は別の認可済み統合で成功後STOP/HOLD、継続接続は未完成です。

**In brief:** the local synthetic fixture demonstrates request, ID notification, claim, reply storage and state confirmation. It does not provide a requester-side authorized canonical reply-body retrieval API, a complete production adapter, or repeated live integration.

## Start here / 最初に：どちらの立場ですか？

| You are... / 利用者 | What you can do now / 現在できること |
| --- | --- |
| Using Dots only / Dotsだけを利用 | Read the examples. This repository is not a ready-to-install Dots connector or a working replacement for your current app. / 単体では実Dotsに接続できません。 |
| Building your own authorized harness / 自分のハーネスを持つ開発者 | Evaluate the independent request/receipt/state engine using the local demo and integration guide. You supply the actual authorized dispatcher, identity and orchestration. / 正規の接続・指名・工程管理は利用側。 |

```text
Your authorized harness → B request/receipt ledger → authorized worker
                                  ↓ committed-reply status/ID
                    your harness retrieves the canonical reply
                    via its authorized read contract, validates it,
                          and releases eligible next work
```

The repository itself is an evaluation reference; **public source availability is not a grant of rights to reuse, redistribute or deploy it**. A redistribution licence has not been specified. / 公開閲覧・評価用のソースです。ライセンスの許諾条件は未指定です。

## Three communication routes (plain language)

| Route | What happens | What it proves |
| --- | --- | --- |
| Parent relay / 親経由 | Worker A → parent Dot → Worker B | The parent carries the message. |
| Native direct / Dots標準の担当間直接連絡 | Worker A → Worker B, using the available in-session collaboration mechanism | In observed active-agent tests, the parent need not relay the result; this is **not** the B engine. |
| Dots Direct B / 独自エンジン経由 | Worker A → B's durable request/state/receipt store → Worker B via an authorized host adapter | The engine can track whether work was issued, claimed and replied to, and retain what happened. Real adapter integration is tested separately. |

**Why build B if native direct communication exists?** Direct communication is useful when the participants are available, but a work ledger that survives process changes, handles missing/ambiguous results, limits authority and preserves a trace is a separate requirement. B aims to provide that missing component, not replace all native communication. Performance of one route is not evidence for another. An orchestrator still supplies task dependencies, final-goal acceptance and the handling of unavailable workers.

日本語：①親経由は統括が逐一取り次ぐ、②Dots標準の担当間直接連絡は起きている担当同士が直接話す、③B経由は私たちが作った通信エンジンに仕事・受領・応答を記録しながら渡す。②の実測結果を③の効果と数えない。B単体は配員・案件完了を自動決定する仕組みではない。

## What is included
- `engine/`: local queue, ID-only readiness events, receipts, reply and history persistence, bounded state and approval metadata, duplicate prevention and restart/stop handling.
- `harness/`: finite synthetic goal test (normal workflow and branch failure isolation). Its deterministic actors and goal driver are test tools, not the production agent launcher or a universal orchestrator.
- `tests/` and `STAGING_SHA256.json`: core acceptance tests and source integrity checks.
- [`stages/work_deadline/`](stages/work_deadline/README.md): optional, synthetic-only extension with separate delivery and finite work deadlines; the original engine and its 14-file integrity set remain unchanged.

Optional activity measurement, utilization tuning and visualization are independent add-ons, not included or required by this release. The communication engine does not depend on them.

**Requester-side read boundary / 返信を読む契約:** `Direct.reply(...)` persists a reply. `Direct.observation(...)` and `Direct.status(...)` expose state, and the fixture event stream exposes request/reply event IDs, not the committed reply body. This public API does not fetch the canonical reply body for the requester. A real harness must provide an explicitly authorized read interface that returns only the correctly scoped canonical reply, checks correlation with the committed request/result, and applies its acceptance rules. For example, [`goal_driver.py` lines 33–35 and 46–59](harness/goal_driver.py#L33-L59) query disposable fixture records directly to validate the test outcome. The local example uses the worker's own computed result and saved-state response, not a demonstrated authorized owner-side reply-body retrieval. These are fixture verification, not an integration recipe or authorization mechanism. The single authorized production observation used a separate private integration; repeated connection is still unproved.

## Try it and integrate it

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
- Request and reply bodies are at most 4,000 characters; request IDs are 2–80 characters (`A–Z`, `a–z`, digits, `_`, `-`). The same logical seat/generation can have at most one ACTIVE request; eligible pending work is FIFO.
- STOP is a logical state/control, not proof of physical AI termination. Unknown or held work is not silently retried or released; the reference does not expose a general production HOLD-resolution workflow.
- A supported host must supply authorization, trusted time, durable atomic storage and actual delivery/worker execution. The fixture host is not safe as a drop-in production authentication or launcher.

日本語：変更していない公開旧コアの送信から返信までの共通上限は30秒。後続の非公開実験用統合版では配達期限と作業期限を分離して32秒の返信を保存しました。新規の任意stageは期限分離の契約だけを使い捨て合成環境で評価できます。実運用には正規host認可・信頼時刻・実workerの紐付けと配送・正本保存の実証が別途必要で、公開stageでそれらを代用しません。

日本語：12月27日01:13、既存のWeb画面から独自B経由で実担当1件を正規受領・正式保存し、owner送信→表示26.676秒、ACK0.168秒。B整数秒記録では配達と受領が同一秒、正式返信保存は+25秒、担当自身の受領→返信完了24.057秒。既存データと未返信を保全し、STOP・期限付きアクセス削除を確認しました。通常の親仲介対照も同じ資料質問に正答（本人初回時計16:13:19 UTC→回答16:13:25 UTC、約6秒）しましたが開始差約10.657秒、親正式保存は非同期で同じ終了境界ではないため高速化は未証明です。本番の明示認可1件は成功、その後BをSTOPしHOLD。成功履歴を保持し、継続稼働や本番全面接続は未証明です。公開ソースだけで実際の接続が完結するわけではありません。

## Scope
Bounded isolated actual-agent and single-request production observations are separate from these reproducible synthetic tests. This reference does not prove cold wake, fixed-person identity, full or repeated production integration, long-running operation, physical termination or actual token/quota reduction.

## 日本語
この公開版は通信・受領・応答・履歴・承認・再起動／停止の独立参照エンジンに限定します。利用量計測・効率評価・可視化は別部品で、本体の必須条件ではありません。再現試験と実AIの本番接続は別です。
