# START — New SD / 導入入口

Aは任意。新SDは既存の正規通信を置き換えることを求めません。まず利用側の必要な能力だけを選びます。このフォルダは純データ接合開発用であり、実AI接続を完結させる全実装ではありません。

## 1. Choose what you need / 必要な部品

| 目的 | 選ぶ部品 |
|---|---|
| 既存の担当記録を共通表示へ変換 | [HARNESS](HARNESS.md)・index.mjs・harness.mjs・bridge.mjs |
| 工程・証拠・依頼記録を検査 | record.mjs・evidence-review.mjs・request-record.mjs（index.mjsから利用可） |
| 実際の依頼・受領・返信・承認・通知の接合 | [A_INTERFACE](A_INTERFACE.md) と既存host機能。必要に応じて別の[Python参考実装](https://github.com/orima1995-create/dd-reference-261226/tree/aea8b697c941e51cd6d4a15b2d03d6feea9c6936/optional_stages/a_interface) |
| 途中停止・独立枝の検討 | [ROLE](ROLE.md)（任意の役割設計） |
| 独自通信の隔離評価 | [旧SD](https://github.com/orima1995-create/dd-reference-261226/blob/aea8b697c941e51cd6d4a15b2d03d6feea9c6936/INTEGRATION.md)（任意・別方式） |

Aの画面、Cloudflare、GitHub、固定6席は必須依存ではありません。実通信、本人認証、正式承認、AIの実行・起床は利用側の正規機能と明示的な検収が必要です。Python参考実装はこのJSフォルダ／npm tarballには含まれません。

## 2. AIへ渡す指示 / Integration brief

> START、A_INTERFACE、HARNESSを読み、既存ハーネスの正規通信・認可・保存・表示を確認してください。必要な部品だけを選択し、既存組織・画面・履歴・権限を保持してください。まず合成データで、信号の表示、案件/担当/依頼の相関、重複・不明・拒否・誤宛先の扱いを確認してください。依頼/受領/返信が必要なら、別の任意接合実装と既存host機能を比較し、不足する正規接合のみ実装してください。人間が許可した有限の実案件1件で同じ依頼の原文、受領、返信、画面を別々に検収してください。未提供の機能はHOLD、欠測はUNKNOWN。表示・配送記録を本人受領や正式承認に格上げせず、勝手な外部公開・課金・認可変更・再実行を行わないでください。

> Read START, A_INTERFACE and HARNESS. Inventory authorized host interfaces; choose only needed components. Preserve the existing organization, UI, history and permissions. Test synthetic signals, correlation, duplicates and failure states first. For a bidirectional integration use authorized host capabilities and the optional reference only as needed. With explicit authorization validate one bounded real request and independently check original, receipt, reply and display. Report unavailable capabilities as HOLD and missing evidence as UNKNOWN. Do not treat display or delivery observations as identity, approval or execution.

## 3. Local check / 再現

```sh
node harness-cli.mjs < examples/render.json
npm test
```

Node.js 20+。追加依存なし。合成試験のみ。npm pack --dry-run と npm pack はローカルの純データパッケージ用であり、任意Python部品は別取得。公開npmレジストリへの登録なし。既存のV8試験記録と利用側で行うnative Node試験は区別する。

## 4. Acceptance / 検収

1. 純データ表示・入力拒否・証拠整合。
2. 利用側の正規原本と案件・担当・版・IDの対応、未知・重複・失敗の区別。
3. 必要な機能だけ実接合：依頼→正規配送→本人受領根拠→相関する返信→表示。正式承認は独立した本人認証とscope確認。
4. 必要に応じて停止復帰・連続運用・性能。受入の範囲を記録する。

[EVIDENCE](EVIDENCE.md) と [REVIEW](REVIEW.md) を参照。公開版はレビュー候補であり、実AI起床や任意のハーネスへの無条件接続を保証しない。再配布ライセンス未指定。
