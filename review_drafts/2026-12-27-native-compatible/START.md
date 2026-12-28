# START HERE — New SD portable source package / 導入入口

このフォルダだけを受け取り側のAIに渡せるように、接合仕様・純データ部品・試験を同梱しています。Aは必須ではありません。**既存の正規通信を置き換えず、新SDのデータ境界を既存ハーネスに接合するための公開レビュー候補です。**

## AIへ渡す指示 / Suggested integration brief

> このフォルダの START.md、A_INTERFACE.md、HARNESS.md、ROLE.md を読み、既存ハーネスで利用可能な正規通信・保存・表示を確認してください。変更は最小限にして、同梱部品の再利用を優先してください。新しい組織や通信方式を強制せず、実行前に既存の認可・宛先・原本参照・利用範囲を確認してください。まず合成データで接合し、次に人間が許可した有限の実案件1件で受入条件を確認してください。未提供の接続はHOLDとして報告し、表示の成功を本人受領や正式承認と混同しないでください。既存機能・履歴を保持してください。

> Read START.md, A_INTERFACE.md, HARNESS.md and ROLE.md. Inventory the host's already authorized communication, storage and display interfaces. Reuse the included pure-data components; minimize changes. Do not assume access, replace the existing transport, or invent a missing route. Test with synthetic records first. With explicit authorization, validate one finite real task, correlated receipt/reply and actual display. Report unavailable capabilities as HOLD; keep existing functionality and history intact.

## Package map

| File | Purpose |
|---|---|
| [A_INTERFACE.md](A_INTERFACE.md) | Semantic connection contract: host request, delivery observations, reply and optional approval |
| [HARNESS.md](HARNESS.md) | JSON/CLI or direct JavaScript integration; synthetic demo |
| [index.mjs](index.mjs) | Single import for display, record/evidence checks and request-record transformation |
| [request-record.mjs](request-record.mjs) | Display-only request record; not a dispatch function |
| [ROLE.md](ROLE.md) | Completion-review role; optional operational guidance |
| [EVIDENCE.md](EVIDENCE.md) | Development observations and limits |
| [package.json](package.json) | Local tests and package manifest |

## Local check

```sh
node harness-cli.mjs < examples/render.json
node request-record.test.mjs
npm test
```

Node 20+; no dependencies or service account required for these local synthetic checks. The manifest also supports `npm pack --dry-run` and `npm pack` for a local tarball; the npm pack commands and native Node subprocess environment have not been executed in the publication review. No npm registry publication or new license.

A source package is sufficient for a receiving developer to begin a compatible integration, not a guarantee that every host offers the necessary connection or that the work is automatically performed. No live transport or credentials included.
