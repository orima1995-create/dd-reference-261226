# New SD / 新SD — native-compatible review package

**既存通信を活かすSDの独立した純データ部品。** A、特定のUI、特定の保存先や固定人数は必須ではありません。

- [START.md](START.md)：最初に読む導入・部品選択・検収の入口
- [A_INTERFACE.md](A_INTERFACE.md)：利用側との依頼・報告・承認の意味契約
- [HARNESS.md](HARNESS.md)：JSON/CLI・JavaScriptの具体的な接合
- [ROLE.md](ROLE.md)：任意の進行監査役（ソクラテス×マジカル）
- [EVIDENCE.md](EVIDENCE.md) / [REVIEW.md](REVIEW.md)：実績、制約、監査課題

このフォルダは純データ部品の接合開発に自己完結するレビュー候補です。実配送・認証・起床・保存・監視・正式承認を実装済みとはしません。必要ならリポジトリの別ディレクトリにある[任意接合参考実装](https://github.com/orima1995-create/dd-reference-261226/tree/aea8b697c941e51cd6d4a15b2d03d6feea9c6936/optional_stages/a_interface)も取得してください。旧SD独自通信は必須ではありません。

## Local check / 合成試験

Node.js 20+、追加依存なし。

```sh
node harness-cli.mjs < examples/render.json
npm test
```

CLIはrender/readのみ。index.mjsは記録・証拠の検査と依頼記録変換も提供します。表示はview-only、非権威、非実行。実環境の認可・配送・受領・品質の確認は別の検収です。

## History / 歴史と制約

[整理前のREADME全文](https://github.com/orima1995-create/dd-reference-261226/blob/aea8b697c941e51cd6d4a15b2d03d6feea9c6936/review_drafts/2026-12-27-native-compatible/README.md) に、旧SDからの転換、失敗、実証の条件、過去の監査を保存しています。現行の独立した部品と歴史的観測を混同しません。

English: a dependency-free pure-data review package, not a live connector. Start with START and use only the authorized host capabilities. The optional Python stage is a separate integration reference. No npm release or redistribution licence is granted.
