# Integration troubleshooting / 組み込みでつまずいたら

These notes summarize practical pitfalls encountered during bounded, isolated development for **ChatGPT Dots subagent handoffs**. They are not an official Dots connector or a production deployment recipe. The public engine and its tests remain synthetic and independent.

## 1. Terminal round trip / 端末の入出力を最初に確認

Before dispatching real work in your authorized environment, run `python -B -c "print(input())"` in an interactive terminal, enter `PING`, and check for the returned `PING` and clean exit. A one-shot command can close stdin, so check both initial and later inputs before reserving a real job. Never enter secrets or bypass a denied permission.

実担当に送信する前に、同じ許可済み環境の対話端末で上のコマンドにPINGを入力し、返答と正常終了を確認。今回、入力が閉じていたため承認後の確認を送れず、依頼そのものが未送信になった。通信速度の失敗とは区別する。

## 2. Delivery and work deadlines / 受領期限と作業期限

A claim is not a completed result. Record dispatch, claim and committed reply separately. A bounded, authorized work deadline may need to be longer than the delivery interval. In an isolated actual-agent observation, receiving in four seconds did not prevent a thirty-second reply deadline from expiring. The public reference does not automatically extend deadlines.

受領したからといって仕事は完了していない。送信・受領・正式保存を別々に計測し、短い配達期限と有限の作業期限を区別する。期限分離を実用にするには接続側の設計・検収が必要。

## 3. Separate runtimes / 同名モジュールを混ぜない

If an existing harness and a B adapter use identical Python module names or different data roots, avoid importing both into one process. A separate, properly authorized private interface can exchange IDs and state instead. This pattern has been exercised with a disposable two-process fixture; the production adapter is not included here.

既存アプリとB連携部品で同名Pythonモジュール・異なるデータ保存場所がある場合、単純に同じプロセスに読み込まない。別プロセスに分け、認可済みの接続口だけでID・状態をやり取りする。合成の結合試験と本番接続は別。

## 4. Unknown is not safe to resend / 結果不明なら勝手に再送しない

Distinguish an unsent request from a delivered or claimed request with no confirmed saved reply. Reconcile persisted IDs and receipts after restart; hold unresolved work rather than automatically resending it. Continue independently eligible work, not dependent final stages. Do not erase prior failed attempts.

未送信・受領済み未回答・正式保存済みを分け、停止や再起動後は保存記録を照合する。曖昧なら保留し、独立した工程だけ進める。過去の失敗を消して成功扱いにしない。

## 5. A local pass is not a live connection / 合成試験と実AIを区別

Start with `python -B examples/local_harness_example.py` and `python -B reproduce.py`. Both use disposable synthetic fixtures. Independently verify real-worker addressing, authorized execution, claim, committed reply and stop behavior through supported interfaces. Leave the live adapter off until the prerequisites are verified. Cold wake, persistent native identity, production compatibility and quota savings remain unproven.

まず公開済みの最小例と再現試験を実行。実担当への接続・本人確認・正式な受領返信・停止は別々に検証する。認可や正規の接続方法が不明ならOFFを維持する。完全休眠起床や利用枠節約を保証するものではない。

See [INTEGRATION.md](INTEGRATION.md) and the actual-agent observations in [README.md](README.md) for scope and evidence.

## 6. User-facing check / 利用者が確認すること

画面の「更新時刻」（何の時刻かも確認）、「依頼の状態」「承認状態」「担当が確認されているか」は別々の情報です。利用するハーネスが正式な状態を表示していれば、まずそれを確認してください。表示がない、古い、または食い違う場合は**未確認**です。新たに送信・起動・設定変更して試す前に、どの段階まで確認済みかを整理してください。

Screen freshness, request state, approval and worker availability are separate observations. Use the harness's supported status and history views where available. Missing, stale or inconsistent evidence means **unknown**. Identify the last confirmed stage before taking any additional action.

| 画面に見えること / What you see | まず確認すること / What to check | 次の一手 / Next step |
| --- | --- | --- |
| PCやスマホで画面は開くが送信・停止が無効 / Screen opens; send or stop is disabled | 画面の更新時刻、利用側の正式な接続状態。履歴表示と現在の稼働表示を区別する。 / Check what the displayed timestamp refers to, freshness and the supported connection status; distinguish history from current availability. | 更新した正規表示でもOFF・不明なら、その仕事を開始できるとは判断しない。 / If the supported status remains OFF or unknown, do not treat it as ready. |
| 未送信 / Not dispatched | 正式な依頼受付と配送の記録を区別する。受付や承認だけでは未配送を否定できない。 / Distinguish accepted intent from confirmed dispatch. | 未送信が正式に確認された場合も、必要な準備・許可を満たすまで保留。 / Hold until prerequisites and authorization are satisfied, even when non-dispatch is confirmed. |
| 送信記録あり・受領未確認 / Dispatch recorded, receipt unconfirmed | 正式な受領記録、配達期限、配送不明の状態を確認する。送信記録は相手の受領を証明しない。 / Check explicit receipt, the delivery deadline and any uncertain-delivery state. A dispatch record is not proof of receipt. | 受領を正式確認できない場合は対象工程と従属工程を保留、再送しない。独立した許可済み工程は継続可。 / If receipt cannot be confirmed, hold the affected branch and its dependants; do not resend. Independently eligible work may continue. |
| 受領済み・返信未保存 / Claimed, no committed reply | 受領時刻、有限の作業期限、正式保存状態。担当の「回答した」という報告と保存は別。 / Check receipt time, work deadline and committed-reply state; a worker's statement is not storage proof. | 有効な範囲で結果を待ち、期限切れ・不明なら該当工程だけ保留。 / Await the result within its authorized window; hold the affected stage on expiry or uncertainty. |
| 保存済み・画面未表示 / Committed, not displayed | 認可済み履歴・正式な返信取得の表示。通信イベントやIDだけでは本文の取得を証明しない。 / Check authorized history or canonical reply retrieval; an ID-only event is not body retrieval. | 認可済みの正本返信本文を取得でき、その依頼との相関を確認できたときだけ表示側を調べる。取得や相関が確かめられなければ未確認。再送しない。 / Investigate presentation only when the authorized canonical reply body has been retrieved and correlated to the intended request. If retrieval or correlation is unconfirmed, mark it unknown; do not resend. |
| 古い承認・期限切れ / Stale or expired approval | 対象となる仕事、現在の承認の状態、期限。古い待ち件数と現時点の承認を分ける。 / Check the intended work, current approval state and expiry, not an old badge count. | 対象に必要な判断だけ明示。既に有効な判断を再度求めない。失効した承認を使わない。 / Request only a genuinely unresolved decision; do not repeat a valid approval or reuse an expired one. |
| 担当不明・利用できない / Worker unknown or unavailable | 正規の担当連絡先として認識されているか。論理席名や過去の画面は実本人・起床を証明しない。 / Check whether the worker is currently confirmed through the supported system; a logical seat or old screen proves neither identity nor wake state. | 担当と実行許可が確認できるまで保留。別の担当を無断で同一人物扱いしない。 / Hold the affected work until the worker and authorization are confirmed; never silently treat a substitute as the same worker. |

正式な状態が不明なときは、現在の許可済みハーネスの記録や、既存の担当タスクの正規画面で確認できる範囲に留めます。問い合わせ・人間の判断が必要なら「どの仕事が、どの段階まで確認済みか／何が不明か／何の許可・判断があれば再開できるか／影響する工程と影響しない工程」を示してください。依頼本文・認証情報・私的な担当識別子を不用意に共有しないでください。正規接続機能がない場合は、承認を増やしても機能が生まれるわけではありません。

If confirmation is unavailable, use only the authorized status/history surface of your existing harness or the ordinary task view exposed by the platform. When human input is genuinely required, identify the affected work, last confirmed stage, missing evidence, exact decision and scope, and what can continue independently. Do not share private bodies, credentials or personal worker identifiers. Additional consent does not create a missing supported interface.

結果の不明な再送、古い承認の流用、履歴の消去、認可の省略、非公開APIの推測、試験用DB・認可の本番転用はしないでください。独立した許可済み工程は継続できますが、安全上の全体停止が必要なら優先します。Bはチームの人数・役割やAの画面・特定の業務DBを強制しません。公開Bはローカル通信契約の評価用であり、互換DBや実担当接続、通知画面の完成品ではありません。

Do not blindly resend uncertain work, reuse stale approvals, erase history, bypass authorization, guess private interfaces, or repurpose fixture databases or credentials for production. Independently eligible work can continue unless a broader safety stop is necessary. B does not prescribe team size, roles, AI COMPANY's UI or an adopter's business database. This public reference demonstrates a local transport contract, not a complete production connector or notification interface.
