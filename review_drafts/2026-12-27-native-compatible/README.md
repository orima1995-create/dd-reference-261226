# Dots Direct B｜通常互換・公開レビュー候補 / Native-compatible review candidate (2026-12-27)

**評価対象は完成製品ではありません。** Dotsユーザーが、既存の担当間通信を利用して仕事を引き継ぎ、人間や親AIが逐一伝言・催促しなくても最終成果を得られるようにする個人研究です。OpenAIの公式製品ではありません。利用制限やアクセス制御の回避を目的としません。

## 前身 / Predecessor

[従来B・固定版（46e94595）](https://github.com/orima1995-create/dd-reference-261226/tree/46e94595b0f5cfcb224eee0500d87162e47e727f) は通信・受領・正式返信記録・履歴・障害時の保留を切り出した独立参照実装です。既存コードや再現試験を置換しません。以前の実AI限定観測は、従来READMEの記述と再現可能な合成試験を分けて評価してください。

本候補は発想の転換：**DD独自通信への置き換えを先に求めず、すでに正当に使える通信・共有保管へ記録部品を合わせる。** そのため現在の純データ部品、固定役割の設計、未解決点を別包にしました。

## 何がDDで、何がハーネスか / Boundary

```text
既存の正規通信・認可済み共有場所
       ↓（取得できるデータ、原本参照）
DD: 独立記録・状態・表示用信号 + 固定進行監査役の方針
       ↓（表示用データ、権威・許可とは別）
利用側ハーネス: ユーザー画面、個別操作、配員、認可、実行
```

|利用者が望む体験|DD側の責務と現状|
|---|---|
|ユーザー↔担当|正規の取得・受領・返信を扱える記録境界。本人への直接操作と実接続は未受入。|
|担当↔担当の可視化|通常通信や共有記録の参照、状態の表現。実統一UIは未受入。|
|ユーザーの任意介入|依頼・回答・承認待ち等の信号を利用側が取得できること。操作や正式な認可はハーネス側。実一連試験未達。|
|最終成果までの進行|固定1役[ソクラテス×マジカル](ROLE.md)を設計候補として同梱。実務効果未検証。他の配員や役割は利用側が選ぶ。|

既存のBコアと保存先（GitHub、ローカル等）を独立に扱う。ここに自動投稿、取得、起床、自動承認、接続アダプタ、実行機構は付属していない。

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

Observed elapsed time was start-to-parent-confirmation; model, cache and execution conditions were not all controlled. This tiny sample does not demonstrate speedup, quota reduction or a DD transport advantage. In a separate three-task exploration, native direct and native+GitHub each passed 3/3; GitHub-only one initial check held 0/3, then a different start-order exploration passed 3/3. The original failures remain, start-order was not controlled; do not interpret this as a reliable comparative success rate.

One real authorized private GitHub text comment was reportedly written/read back and checked by an independent reviewer (12/12 display checks). A harmless SVG file with a fixed link was saved and read back; actual UI rendering, PNG/JPEG round trip and authorized agent integration were not demonstrated. An observed early stop after candidate preparation required a user follow-up; the new role is intended to address this but has not been tested.

## Reviewer invitation / レビュー依頼

Please read the [predecessor](https://github.com/orima1995-create/dd-reference-261226/tree/46e94595b0f5cfcb224eee0500d87162e47e727f), this candidate and [known gaps / review agenda](REVIEW.md). Be critical: what is already useful, what remains missing, what should be accepted, held or rejected, and what changes would make the next authorized practical test meaningful? Distinguish public reproducibility, reported observations and hypotheses. Do not assume any support for private platform interfaces, unattended wake, or bypassing access restrictions.

This is a separate public review artifact, not a release of the previous engine or a production product. No new license, platform authentication, or execution rights are provided.
