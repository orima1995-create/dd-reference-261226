# New SD review agenda / 新SDの監査・問題点の洗い出し

New SD (B′) is for critical review, not for deployment. Compare it with [Original SD (B), the previous independent reference](https://github.com/orima1995-create/dd-reference-261226/tree/46e94595b0f5cfcb224eee0500d87162e47e727f) and the original [README](https://github.com/orima1995-create/dd-reference-261226/blob/46e94595b0f5cfcb224eee0500d87162e47e727f/README.md). If a claim cannot be reproduced from public files, record it as reported or unknown, not verified.

## 現時点で見つけた未解決事項（優先順位）
| 優先 | 問題 | なぜ困るか | 次に必要な証拠 |
|---|---|---|---|
| P0 | 正規の受信先・取得契約未成立 | 既存の通信に情報があっても外部ハーネスから正式な相手・返信・履歴が取得できるとは限らない | サポートされた接続で本人受領と原本返信を個別照合 |
| P0 | 状態封筒の項目不足 | 現在の変換部品にはevent/case/kind/state/title/blocksだけ。発信・宛先・工程・版・観測時点・根拠の統一モデルは未完成 | 必須・任意・未知の区分を決め、欠損や誤相関を拒否するデータ契約 |
| P0 | 真正性・認可は別 | 整合した架空参照や模倣された封筒も形式上成立し得る。表示された承認要求は実行許可でない | 正規の提供元と独立した原本照合。外部本文から自動承認しない |
| P0 | 進行役の実用効果なし | 固定の役割カードは方針であり、自律継続を保証する実装ではない | 事前に正解を知らない通常業務で、早期完了や反復、依存枝を有限試験 |
| P1 | 案件の動的構造不足 | 記録validatorは必須工程一覧と採点の形式のみ。依存関係、C'・Z'の版、採否、探索予算のデータは統一されていない | 旧C/Zの履歴保持、独立枝の区分、予算終了のレビュー記録と否定例 |
| P1 | 画像の経路が一部のみ | SVG保管と固定リンクの返読は報告済み、PNG/JPEGの名前付き保存→取得→実UI表示は未検証 | 無害な画像1枚を認可済み保存先で同一性・閲覧範囲・実表示確認 |
| P1 | UI・エラー・承認通知・介入未接続 | 表示データを作るだけでは通知や利用者への到達、担当本人への任意介入は成立しない | 正規入口で実表示と正式な操作結果を分けて観測 |
| P1 | 比較試験の交絡 | 実務の数件・合成試験だけでは速度やコストの優位を示せない | 同条件、同数、共通の時間境界・品質基準で再測。失敗も分母に含める |
| P2 | 保存先の差 | 実運用の報告はGitHubのみ。ローカル/同期クラウドの競合や欠落を未確認 | 保存先ごとの正規読み書きと失敗・復旧の受入。同期フォルダを稼働DB正本にしない |
| P2 | 利用枠と長期運用 | 実消費・停止後の再開・長期稼働の保証なし | 観測可能な範囲だけ記録し、未測定をゼロや推定消費としない |

## 公開コードへの反証
- `record.mjs`：空工程、重複ID、未完了、採点不合格、成果参照不一致は区別できるか。必須事項の定義主体と変更履歴は表現できるか。
- `evidence-review.mjs`：明示nullと欠損、矛盾と不明、未確認の参照数を区別できるか。形式整合と原本確認を取り違えないか。
- `bridge.mjs`：本文やURLを動作させず表示データとして扱えているか。HTML/Markdown埋め込み、上限、重複、状態、受領記録をどこまで区別できるか。候補カードの非権威フラグだけで実ハーネスの安全が成立するとは限らない。
- [ROLE.md](ROLE.md)：助言・監査役の責務がBの通信と利用側の判断を混ぜていないか。ゴール再定義や停止条件に過不足がないか。役割カードが実行機構になっていないことを判定する。
- 外部サービスの非公開API、認可・利用上限の回避、無断再起動や自動承認の実装は対象外。

## 監査結果の様式 / Requested response from reviewers
For each item, mark **accept / revise / reject / unknown**, cite the exact source file and section, state a concrete counterexample, and distinguish a reproducible test, a reported observation, and an untested proposal. Identify which missing requirement prevents an actual authorized deployment. Do not mistake a successful synthetic test for production evidence. Consider whether the new package is genuinely simpler than the predecessor, whether state and evidence are clear, and whether a standard existing harness could consume the records without taking on B's missing responsibilities.
