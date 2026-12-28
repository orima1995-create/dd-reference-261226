# Subagent Direct (SD)｜新SD・通常互換レビュー候補 / New SD (2026-12-27)

> **名称変更 / Project rename (2026-12-28):** Subagent Direct（サブエージェント・ダイレクト、SD）の **新SD（B′）** です。前身の「Dots Direct B / DD」は **旧SD（B）** と呼びます。新SDは既存の正規通信を活用する方式で、旧SDの独自通信エンジンとは別の実績として評価します。歴史記録・固定コミット・コード識別子・URLは保持します。改名は機能追加・実接続済みの宣言ではありません。
>
> This native-compatible review candidate is **New SD**, formerly B′. Its predecessor is **Original SD (旧SD, B)**. Existing evidence boundaries and release limitations remain unchanged.

[旧SD・共通入口 / Original SD and project overview](../../README.md)

**評価対象は完成製品ではありません。** Dotsユーザーが、既存の担当間通信を利用して仕事を引き継ぎ、人間や親AIが逐一伝言・催促しなくても最終成果を得られるようにする個人研究です。OpenAIの公式製品ではありません。利用制限やアクセス制御の回避を目的としません。

## パッケージを渡すだけで接合開発を開始 / Portable integration

**[START.md](START.md) から始める。** 接合先のAIへこのフォルダ一式を渡してください。[A_INTERFACE.md](A_INTERFACE.md) に接続口の仕様を同梱し、[index.mjs](index.mjs) で純データ部品をまとめて利用できます。Aや固定の役割・人数は不要です。実配送は既存の正規通信を利用側が接合します。接合先の機能や認可がない場合は未成立として扱います。

The folder is now self-contained for **integration development**, not a plug-and-play live connector. The request-record transform and its eleven synthetic tests are included. Existing generic JSON CLI remains render/read only; the single JavaScript entry also exposes the other pure functions. See START.md for local packaging and the integration brief.

## 2026-12-28｜実務反映と汎用ハーネス入口 / Practical reflection and generic entry

**Aは管理・観測するハーネス、Bは通信・記録の境界。SDは、親への伝言集中を減らし、仕事と知識を継続させる思想です。** 新SDは既存の正規通信を活かすため、特定のA、GitHub、人数、役割を必須にしません。

```text
authorized native agent communication + chosen storage
                  ↓ existing records / provenance
          New SD pure-data components
                  ↓ display-only JSON / Markdown
       any compatible host (A is one example)
```

- [汎用ハーネス接合ガイド / Harness quick start](HARNESS.md): executable JSON data entry (JavaScript API and stdin/stdout CLI), synthetic example and acceptance ladder.
- [最新実証 / Evidence update](EVIDENCE.md): 8/8 practical PC readbacks, one post-to-PC observation of 47.12 s; owner-confirmed zero AI invocation for that reflection, runtime logs not independently reobtained. This is not an agent response-time benchmark.
- [実行例 / Example](examples/render.json): no external service or credentials required.
- [Package manifest](package.json): local tests, no dependencies, private npm package. No production or redistribution claim.

```sh
node harness-cli.mjs < examples/render.json
npm test
```

The new generic entry only renders/reads data using the existing bridge. It does not provide agent launch, send/receive, authentication, storage connectors, polling, approval or live execution. User-to-worker-to-host round-trip acceptance is still open. The original modules, protocol marker, historical evidence and paths remain unchanged. The latest pure-adapter V8 check passed 24/24 synthetic tests; native CLI execution and independent review are not claimed.

## 前身 / Predecessor

[従来B・固定版（46e94595）](https://github.com/orima1995-create/dd-reference-261226/tree/46e94595b0f5cfcb224eee0500d87162e47e727f) は通信・受領・正式返信記録・履歴・障害時の保留を切り出した独立参照実装です。既存コードや再現試験を置換しません。以前の実AI限定観測は、従来READMEの記述と再現可能な合成試験を分けて評価してください。

本候補は発想の転換：**旧SD独自通信への置き換えを先に求めず、すでに正当に使える通信・共有保管へ記録部品を合わせる。** そのため現在の純データ部品、固定役割の設計、未解決点を別包にしました。

## なぜこの新方式が生まれたのか / How this direction emerged

最初から「GitHubでAIを管理する仕組み」を作りたかったわけではありません。個人開発者はChatGPT Dotsを使い、時計研究や内製開発を複数の担当AIに任せていました。しかし親AIが依頼を要約し、途中の成果を完成と扱い、待機や失敗のたびに人間へ判断を戻すことがありました。解決したかったのは、既存の契約と正規の通信手段の範囲で、この取次ぎ・手戻り・途中放棄を減らすことです。

|段階|試したこと・観測されたこと|次の設計判断|
|---|---|---|
|1. 通信を親の思考から分ける|前身Bを、宛先、依頼、明示受領、正式返信、履歴、不明状態、障害分離を扱う小さなエンジンにした。固定条件での合成試験26/26。|人間や親AIの毎回の判断に頼らず、記録の状態を確認できるようにする。|
|2. 実担当で確認する|隔離環境で起動済み実担当2名が固定4工程を4/4完遂、途中親指示0と報告。別試行2/4の失敗もあった。|限定的な成功であり、任意の相手、未知の作業、既存の本番環境、長期実行の証明にはしない。|
|3. 本番へつなぐ|受領4秒でも30秒以内の正式保存に失敗した試行、後に限定本番1件の正式保存26.676秒成功、さらに後続本番は登録形式不一致で送信前に失敗したと報告。|通信エンジンの合成合格と実接続の成立は別。本番接続の未達を残し、単発成功から速度・継続を断定しない。|
|4. 接続境界を小さくする|前身ではハーネスが拾える最小信号を分離した。受信済みJSONの表示だけを扱い、組織・画面・判断を通信コアへ取り込まない。|利用先に合わせてSD全体を改変するより、共通の情報の境界を整える方が再利用しやすいという仮説。|
|5. 前提を反転する|開発者の提案：既存の正規通信で実担当同士が連絡し、共有の場所に資料と結果を残せるなら、旧SD独自通信への置換を必須にする必要はない。通常の担当間通信＋私有GitHubで複数工程、独立査読、差戻しまで完遂したと報告。|従来Bを残し、既存の通信・保存先へ合わせられる純データ記録と信号を先に独立させる。新方式での通信そのものを前身Bの実績に足さない。|
|6. まだ人間の催促で止まる|新方式の候補を整理・検収したあと、残工程があるのに親が次へ移行せず、利用者から追加指示を受けた。|通信が成立するだけでは完遂能力を保証しない。そこで固定の進行監査役ソクラテス×マジカルを設計。工程の代替、必要なゴール再定義の提案、有限の終了条件を明示する。|

上の実担当・本番・実務観測は開発者側の報告で、生ログは非公開です。前身の公開記録は [Observed actual-agent experiments](https://github.com/orima1995-create/dd-reference-261226/blob/46e94595b0f5cfcb224eee0500d87162e47e727f/README.md#observed-actual-agent-experiments-reported-evidence-not-reproduced-by-the-public-tests)、[最小信号表示の公開部品](https://github.com/orima1995-create/dd-reference-261226/tree/46e94595b0f5cfcb224eee0500d87162e47e727f/optional_stages/signal_view)。原点、実験、失敗、設計変更と仮説を混同しないでください。

**新方式は前身の失敗をなかったことにするものではありません。** 前身Bが保持する通信・受領・履歴・不明状態の考え方は維持する。変えたのは、既存の正規通信を使えるなら独自通信へ置換することを必須にせず、ハーネスが取得できる情報境界を先に整理すること。追加した固定の進行監査役は、通常の通信では解決しきれなかった早期停止に対する仮説です。いずれも実環境との連続接続や人間の負担削減は未証明。

**English:** The original problem was practical reliance on a parent Dot that could reinterpret work, relay messages, or stop at an intermediate result. B separated request/receipt/reply, persisted history and failure state. Synthetic core tests passed, and bounded actual-agent tests were reported, but a four-step test also failed, a received request missed the save deadline, and a later one-request production success did not establish repeatability. The next production attempt failed before dispatch. The former signal-view stage already explored a smaller display-only boundary. The developer then proposed a reversal: if authorized native agent communication and shared storage already work, do not require replacing them before using B's recording ideas. Reported native+GitHub research work and review/correction supported investigating this path, not a claim of B transport success. A further observed premature halt, even in the new workflow, motivated the one fixed review role, Socrates × Magical. This is a proposed way to review alternatives, goal revisions and finite termination. It is not a new autonomous execution or wake mechanism. Neither practical improvement nor complete integration has yet been established.

## 何が新SDで、何がハーネスか / Boundary

```text
既存の正規通信・認可済み共有場所
       ↓（取得できるデータ、原本参照）
新SD: 独立記録・状態・表示用信号 + 固定進行監査役の方針
       ↓（表示用データ、権威・許可とは別）
利用側ハーネス: ユーザー画面、個別操作、配員、認可、実行
```

|利用者が望む体験|新SD側の責務と現状|
|---|---|
|ユーザー↔担当|正規の取得・受領・返信を扱える記録境界。本人への直接操作と実接続は未受入。|
|担当↔担当の可視化|通常通信や共有記録の参照、状態の表現。実統一UIは未受入。|
|ユーザーの任意介入|依頼・回答・承認待ち等の信号を利用側が取得できること。操作や正式な認可はハーネス側。実一連試験未達。|
|最終成果までの進行|固定1役[ソクラテス×マジカル](ROLE.md)を設計候補として同梱。実務効果未検証。他の配員や役割は利用側が選ぶ。|

既存のBコアと保存先（GitHub、ローカル等）を独立に扱う。ここに自動投稿、取得、起床、自動承認、実通信接続アダプタ、実行機構は付属していない。今回追加の汎用入口は純データの入出力に限る。

## 同梱したもの / Included

Pure-data JavaScript, no dependencies, network or system access in the three components. Tests use invented records only. The previous independently reviewed validators and display converter are copied from the development snapshot; the bridge files only add ES module export / test entry lines for packaging. This folder is not a licensed redistribution offer; the repository's previously stated licensing position is unchanged.

| file | purpose | historical independent acceptance (reported) |
|---|---|---|
| [record.mjs](record.mjs), [record.test.mjs](record.test.mjs) | required steps, evidence and final-result consistency; READY or HOLD | 36 author / 11 additional independent |
| [evidence-review.mjs](evidence-review.mjs), [evidence-review.test.mjs](evidence-review.test.mjs) | associate claimed reviews with reference records, keep uncertainty | 38 author / 14 additional independent |
| [bridge.mjs](bridge.mjs), [bridge.test.mjs](bridge.test.mjs) | envelope ↔ display-only Markdown/card; no authoritative or executable result | 23 author / 18 additional independent |
| [ROLE.md](ROLE.md) | fixed completion-review role, legitimate alternatives and finite stop conditions | design only |
| [REVIEW.md](REVIEW.md) | gaps, counterexamples and reviewer checklist | open review |

Optional local reproduction (recent Node.js with ES module support; no platform account required):
```sh
node record.test.mjs
node evidence-review.test.mjs
node bridge.test.mjs
```
2026-12-27: source functions and the synthetic test bodies were rerun in a JavaScript V8 evaluation environment: 36/36, 38/38, 23/23 (97/97). This is not an independent native Node CLI run or an actual Dots connection test. No private fixtures are published. Structural consistency is not authenticity, authorization, delivery, or acceptance of actual work.

## 実務観測の区別 / Reported observations, not publicly reproducible evidence

The following are anonymized developer-reported observations, not proof reproducible from this folder. Actual private source material is intentionally omitted.

|試験|通常親経由|通常担当間通信＋共有GitHub|
|---|---:|---:|
|中難度の複数工程1件・最終採点10/10|207秒、親の途中中継3通|222秒、途中中継0|
|高難度の複数工程1件・最終採点10/10|253秒、親の途中中継3通|274秒、途中中継0、初回査読失敗→修正1回|

Observed elapsed time was start-to-parent-confirmation; model, cache and execution conditions were not all controlled. This tiny sample does not demonstrate speedup, quota reduction or an Original SD transport advantage. In a separate three-task exploration, native direct and native+GitHub each passed 3/3; GitHub-only one initial check held 0/3, then a different start-order exploration passed 3/3. The original failures remain, start-order was not controlled; do not interpret this as a reliable comparative success rate.

One real authorized private GitHub text comment was reportedly written/read back and checked by an independent reviewer (12/12 display checks). A harmless SVG file with a fixed link was saved and read back; actual UI rendering, PNG/JPEG round trip and authorized agent integration were not demonstrated. An observed early stop after candidate preparation required a user follow-up; the new role is intended to address this but has not been tested.

## Reviewer invitation / レビュー依頼

Please read the [predecessor](https://github.com/orima1995-create/dd-reference-261226/tree/46e94595b0f5cfcb224eee0500d87162e47e727f), this candidate and [known gaps / review agenda](REVIEW.md). Be critical: what is already useful, what remains missing, what should be accepted, held or rejected, and what changes would make the next authorized practical test meaningful? Distinguish public reproducibility, reported observations and hypotheses. Do not assume any support for private platform interfaces, unattended wake, or bypassing access restrictions.

This is a separate public review artifact, not a release of the previous engine or a production product. No new license, platform authentication, or execution rights are provided.

## 20:57 追加設計・既存ハーネスとの接合差分 / Integration check

開発者の次の提案は、GitHubへの書き込みと読み取りを、新SDが利用する任意の保存先の入出力境界として整理することです。利用者にとっては一本の入口ですが、GitHubを必須にはしません。既存の認可済み接続を利用できることが前提で、新SD自身がプラットフォームの認可・起床・利用上限を肩代わりするものではありません。本文、画像参照、状態、受領などを実際の取得結果と区別し、取得に失敗した場合は不明・保留と記録します。

最新の実機上の既存ハーネス候補ソースとの読取照合では、以前の信号表示部品は従来の信号ビュー構造を必要とし、新方式の表示封筒をそのまま渡すと不明・保留となりました。旧部品の既存単体試験は合格しています。これは既存画面全体の失敗ではなく、表示用のデータ契約が異なることを示します。実ハーネス本番の接続・表示・操作は未検証。次の候補は既存画面用の純データ表示変換を追加し、実際のGitHub記録（認可済み経路で読み取ったもの）との整合を確認することです。新しい実行・起床経路ではありません。

**English:** The next proposed abstraction is a user-authorized storage input/output boundary: GitHub is one possible provider, not a required service. A read-only check of existing harness candidate code found that its previous signal-view schema does not directly accept the new display envelope; the earlier unit test passed and the new-format projection was held as incomplete. This is a format mismatch, not proof of production integration or a new connection. Read-only adaptation and separately authorized practical acceptance remain to be evaluated.
