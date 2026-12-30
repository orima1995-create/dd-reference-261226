# DW 任意補遺 • プログラムからのAndo通知

Python 3.10以降の標準ライブラリで、台帳から書き出した案件を最大3件ずつ通知します。DW本体のインストールにこの補遺は不要です。公開版で確認した範囲は模擬送信までです。実際の起床は通知先で別途確認してください。

## 手元で試す

controller.py と test_controller.py を同じフォルダーに置き、次の内容を queue.json として保存します。実データや鍵、状態ファイルは公開リポジトリの外に置きます。

```json
{"items":[{"id":"example-01","kind":"new","title":"通知確認","revision":"1","status":"pending","expires_at":null}]}
```

```bash
python -m unittest -v test_controller
python controller.py --queue queue.json --dry-run
```

両方とも通信・鍵・履歴更新はありません。notify は候補です。対象は pending の new、artifact、deadline、approval。期限はUnix秒または null。更新時は revision を変えます。同一案件の複数版は台帳側で現行版だけに絞ります。

## 許可された宛先に1件だけ送る

1. Andoで利用を許可されたプログラム専用の登録情報を用意します。環境変数 ANDO_CREDENTIAL_FILE に api_key を含むローカルJSONのパスを指定します。代わりに ANDO_API_KEY も使えます。旧版のフォルダー先頭ファイルの自動選択は廃止しました。
2. 下の RECIPIENT を確認済みの宛先IDに置換します。状態ファイルは送信元・宛先・キューごとに分け、同じローカルパスを継続利用します。表示される件名だけを送ります。テストには機密情報を含めません。

```bash
python controller.py --queue queue.json --member-id RECIPIENT --state state.json
```

3. sent と message_id をAndoの記録と照合します。同じ入力で900秒以内に再実行すると skip_duplicate_lease になります。4件以上は defer_limit となり、次回に回ります。受信先の作業開始と返信を元メッセージに結び付けて確認し、台帳を processing または done に更新します。pending のまま900秒経過すると再通知対象です。
4. 定期化は実環境で確認した後に行います。通知の重複抑止だけでは、業務の二重実行は防げません。受信側で処理権を取得し、処理結果を確認してから完了を記録します。

## 障害と移行

- JSONと1行ずつのSSE data応答に対応。送信結果が不明なら終了コード2。pending に残った案件は自動再送しません。別案件は次回も処理できます。台帳取得や入力検証の異常も正常な空箱として扱わず、非ゼロ終了を監視してください。
- 復旧時はスケジュールを止め、送信プロセスの終了を確認し、状態をバックアップします。送信元履歴とID・時刻を照合します。到達済みなら台帳を更新し、当該指紋の seen に送信Unix秒、receipts にメッセージIDを記録して当該 pending だけ外します。未送信が確定した場合のみ該当 pending を外して再判定します。不明なら保留を維持します。残った .lock ディレクトリは稼働プロセスがない場合に限り解除します。
- 旧版の seen にはプレビューや上限超過分が含まれる場合があります。履歴を一括削除せず、未処理の対象ごとに実送信と照合してください。ロックは同じローカル状態を使う送信処理向けです。複数端末間の排他は保証しません。
