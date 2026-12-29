# Dots Awakening (DW) — 最新公開参照版 / Latest public reference

**AIの寿命と、仕事の寿命を切り離す。**  
Work continuity, not agent uptime.

Dotsを使い、内部PM・担当同士の直接通信・担当交代・共有記憶・独立査読による組織運用を導入するための、非公式の運用パッケージ。外部ハーネスは要件ではありません。

**[DW v0.3.1 — START HERE（導入入口）](dots-awakening/v0.3.1/START_HERE.txt)** · [概要・対象者](dots-awakening/v0.3.1/README.md) · [10ファイル一式](dots-awakening/v0.3.1/) · [有限実証と限界](dots-awakening/v0.3.1/EVIDENCE.md) · [任意の報告トッピング](dots-awakening/v0.3.1/REPORTING_OPTIONS.md)

ユーザーは一式をDotsに渡して導入を依頼します。AI向けの導入・教育・検収・定着指示を含みます。報告の表示項目・タイミング・形式は利用者が任意で選択できます（自動報告プログラムは含まれません）。正規機能の可否は環境ごとに確認し、第三者の一括導入・長期復元・性能優位は未検収です。公開参照・評価用で、公開再配布ライセンスは未指定です。

For users who want their Dot to coordinate multi-step work, not only answer questions. Give your Dot the complete [v0.3.1 directory](dots-awakening/v0.3.1/) and the [START HERE instructions](dots-awakening/v0.3.1/START_HERE.txt). No external harness is required. Supported capabilities must be tested in each environment.

[Previous DW v0.3](dots-awakening/v0.3/README.md) · [DW v0.2](dots-awakening/v0.2/README.md) · [Existing SD/DD reference project](#subagent-direct-sd)

---

## Subagent Direct (SD)

**既存のAI組織を、既存のハーネスで使うための通信・記録・信号の独立部品。**
Subagent Direct is a reference project for agent communication, records and typed signals, designed to integrate with an existing authorized harness.

A（AI COMPANY）は利用側ハーネスの一例であり、SDの必須依存ではありません。特定のAI、人数、UI、GitHub、Cloudflare、データベースを必須にしません。親AIの通常の本文中継や人間の催促を減らし、担当の相談・障害・成果・受領・返信を正しく扱うことが目的です。

**現在は公開レビュー用の参照実装です。** 実AIとの接続、起床、本人性、正式承認、第三者環境での常用、性能優位を保証する完成製品ではありません。OpenAI等の公式製品ではなく、アクセス制限や利用上限の回避を目的にしません。

## Start here / 最初に

| やりたいこと / Goal | 入口 / Entry |
|---|---|
| 既存ハーネスに新SDを追加 / Integrate with an existing harness | [新SD START](review_drafts/2026-12-27-native-compatible/START.md) |
| 依頼・受領・返信・承認の接合契約 / Request and report contract | [A_INTERFACE.md](A_INTERFACE.md) |
| 接合用のPython参考実装 / Optional Python reference | [A interface stage](optional_stages/a_interface/README.md) |
| 独自通信を隔離再現 / Reproduce original transport | [旧SD integration](INTEGRATION.md) |

AIへ渡す場合：このリポジトリの固定版と上記STARTを読ませ、既存の正規接続を棚卸しし、必要な部品だけを選び、合成試験から接合する。既存の画面や組織を置換しない。提供されていない能力はHOLD。

For an integrating AI: provide a pinned repository revision and START. Reuse the host's authorized interfaces, choose only the needed modules, test with synthetic data, and report unsupported capabilities as HOLD.

## Architecture / 責務

```text
Existing harness / 既存ハーネス (A optional)
  workflow decisions, owner UI, approved intervention
                ↕ semantic contract
SD: records, correlation, typed signals, request/reply boundary
                ↕ authorized integration
Native agent communication or Original SD reference transport
  host owns actual identity, routing, invocation and permissions
```

SDは信号・記録・相関を扱う。ハーネスは信号を使い、工程の依存関係・人間の判断・配員・表示を扱う。配送記録は本人受領ではなく、表示成功は実行や承認ではない。担当交代時の論理席・知識の継承と本人性・認可の継承も別。

## Components / 必要な部品だけを選ぶ

| 区分 | 部品 | できること・限界 |
|---|---|---|
| 新SD / native-compatible | [portable JS package](review_drafts/2026-12-27-native-compatible/START.md) | データ整合・証拠確認・表示用封筒・依頼記録。実通信なし |
| 任意接合 / host adapter | [A interface](optional_stages/a_interface/README.md) | 依頼・通知待ち・報告・承認・定型反映の参考部品。現実のhost配線は別 |
| 旧SD / original | [engine](INTEGRATION.md) | 独立通信のローカル参照エンジン |
| 旧SD拡張 / optional | [peer reports](optional_stages/peer_reports/README.md) | 担当間通信・障害/相談/承認要求等の信号・正式返信取得の隔離fixture |
| 旧SD拡張 / optional | [signal view](optional_stages/signal_view/README.md) | 取得済み信号の読み取り専用表示。新SD封筒と同一形式ではない |
| 旧SD拡張 / optional | [work deadline](stages/work_deadline/README.md) | 配達期限と作業期限を分ける隔離評価 |
| 進行監査 / optional | [ROLE](review_drafts/2026-12-27-native-compatible/ROLE.md) | ソクラテス×マジカルの役割設計。起床・実行プログラムではない |

旧SD（B）と新SD（B′）は別方式。旧SDを新SDの必須依存にせず、独自通信を使う必要がない環境では既存の正規通信を活用する。各stageは独立した再現単位で、過去の固定マニフェストとテストを保持する。

## Reproduce

- 新SD: [START](review_drafts/2026-12-27-native-compatible/START.md) のNode.js合成試験。
- 旧SD: [INTEGRATION](INTEGRATION.md) と [旧固定版の再現条件](https://github.com/orima1995-create/dd-reference-261226/blob/aea8b697c941e51cd6d4a15b2d03d6feea9c6936/README.md#reproduce) に従い隔離試験。
- 任意stage: 各READMEの個別試験。実AIや外部サービスへの接続は試験数に含めない。

## Evidence / 実証と未達

[新SDの実績と限界](review_drafts/2026-12-27-native-compatible/EVIDENCE.md) · [監査課題](review_drafts/2026-12-27-native-compatible/REVIEW.md) · [旧SDの公開時点の全記録](https://github.com/orima1995-create/dd-reference-261226/blob/aea8b697c941e51cd6d4a15b2d03d6feea9c6936/README.md)

限定実AI観測、合成再現、実運用、第三者再現は別の証拠。現行公開版は第三者が接合開発を始めるための材料であり、実環境での認可付き往復や性能向上を保証しない。最新の非公開開発を公開版へ自動的に含めない。

## History / 研究記録

長い開発経緯と過去の成功・失敗は固定コミットで保持する。現在の入口を簡潔にするため、履歴をここで重複掲載しない。

- [旧SD・全README（整理前固定版）](https://github.com/orima1995-create/dd-reference-261226/blob/aea8b697c941e51cd6d4a15b2d03d6feea9c6936/README.md)
- [新SD・全README（整理前固定版）](https://github.com/orima1995-create/dd-reference-261226/blob/aea8b697c941e51cd6d4a15b2d03d6feea9c6936/review_drafts/2026-12-27-native-compatible/README.md)
- [旧SDの前身固定版](https://github.com/orima1995-create/dd-reference-261226/tree/46e94595b0f5cfcb224eee0500d87162e47e727f)
- [旧SD troubleshooting](TROUBLESHOOTING.md) · [peer reports integration](PEER_REPORTS_INTEGRATION.md)

## Observed actual-agent experiments (reported evidence, not reproduced by the public tests)

[旧SDの実AI観測の原記録](https://github.com/orima1995-create/dd-reference-261226/blob/aea8b697c941e51cd6d4a15b2d03d6feea9c6936/README.md#observed-actual-agent-experiments-reported-evidence-not-reproduced-by-the-public-tests)。過去の観測条件と失敗を含む。合成テストの合格と合算しない。

## Licence / 利用条件

No public redistribution licence has been specified. 公開参照・評価用のソースであり、再配布・改変等の新しい許諾をこの整理で付与しません。
