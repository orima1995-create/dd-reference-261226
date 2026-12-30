# 資料待ちのとき、ほかに進める仕事はあるか

東社の送料が分からないとき、３社の順位を決めるのはまだ早い。一方、北社と南社の原本は今すぐ確認できます。工程の一部だけが止まった時に、この違いを見落とさないための任意の判定プログラムです。

## 手元で１回試す

Node.js 18以上を使用。パッケージのルートで実行します。追加パッケージ、登録、通信は不要です。

```sh
node work-check/test.cjs
node work-check/decide.cjs < work-check/example.json
```

PowerShellで２行目を試す場合は `Get-Content -Raw -Encoding utf8 work-check/example.json | node work-check/decide.cjs` を使用します。日本語が扱えるUTF-8環境を使ってください。

最初のコマンドで合成42件の判定を検査します。次のコマンドは[見積もりの入力例](example.json)を読み、ACTを返します。readyに北社・南社の照合、blockedに東社の送料と最終比較が並びます。まだ照合を始める前の例です。次に、入力例のコピーで北社・南社のstateをDONE、evidenceをそれぞれの検収記録の参照に変更して試してください。結果はWAITに変わります。これは、図解ガイドの日帰り計画とは別の架空の見積練習で、資料待ちを局所化する同じ判定構造を示します。日帰り計画を実際に実行した試験ではありません。本番の台帳を練習に使わないでください。

| 返り値 | 次の動き |
|---|---|
| ACT | 着手候補があり空き枠もある。優先順位、現時点の権限、担当の重複を再確認して許可範囲で着手。候補すべての同時実行を指示しない |
| RECHECK | 台帳の版、依存関係、配員、根拠などを確かめる。分からない部分を完了扱いしない |
| WAIT | 実作業中か、保留条件が記録されている。再開条件と保存先を確認して待つ |
| COMPLETE | 対象内がすべて検収済み。空の範囲は対象なし。成果物の妥当性は別途確認 |
| STOP | 利用者の明示停止、または共通の制約。未完の仕事を合格にしない |

## AIが組み込む場合

既存の進行役と統括役が、開始・再開時、障害発生時、成果回収後、終了報告の前に、管理範囲ごとに最新の記録を確認します。利用者の停止、安全上の制約、権限の制限を常に優先します。判定は読み取り専用で、配員・通知・終了・再起動を行いません。ACTは新しい権限を与えません。導入先の正式な機能で呼び出せないときは自動適用をUNSUPPORTEDとし、[運用規約](../PROTOCOL.md)の手動確認を残します。

- 入力はJSON１件。scopeは範囲、revisionとexpected_revisionは観測版と期待版、inventory_completeは棚卸し完了の真偽、free_slotsは確認済みの空き枠数。user_stopは明示停止の真偽。globalはstate（CLEAR、BLOCKED、UNKNOWN）とevidence、制約ありならreason。checkpoint_refとresume_refに保存記録と再開条件または終点の参照を記入。
- tasksは依存先を含め最大1,000工程。各工程に一意のid、state、permission（ALLOWED、UNKNOWN、BLOCKED）、必須の先行工程を示すdeps配列、根拠を示すevidenceを指定。欠けた依存先や循環は再確認。
- READYは未担当でconditions_metが真。DONEは検収と保存の証拠が必要。HOLDや個別の権限待ちはblocker・resumeとcondition_currentが真。RUNNINGとREVIEWはowner・resumeとobservation_currentが真。ASSIGNEDは配員だけ、UNKNOWNは未確認。独立した候補がある場合もrecheckを別に確認する。
- stop_allowedは今回の判定がWAIT・COMPLETE・STOPのいずれかを表す値。ホストの終了権限ではありません。入力内容の真偽や鮮度は呼出側が確認し、直前に版が変われば判定し直します。二重実行を防ぐ処理も実行側の責任です。

[検収票](../ACCEPTANCE.md)のT06・T15で、判定後に実際に進んだ仕事と成果を確認します。合成入力の成功だけで合格を記入しません。
