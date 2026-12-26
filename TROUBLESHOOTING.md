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
