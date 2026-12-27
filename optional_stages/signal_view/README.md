# Optional offline signal view / 任意追加・オフライン信号表示

**Display-only reference, not a connector / 表示専用の非公式参照部品。** This stage is separate from the unchanged B core and the peer/report stage. It consumes JSON that an existing harness has already received through its own authorized channel. It does not obtain credentials, authenticate the input, access a database, call a platform, send an instruction, wake an AI, or approve work.

## 日本語：何ができるか

Bや利用者自身の既存ハーネスから受信済みの信号を、本文を含まない表示用JSONへ整理します。相談・障害・承認希望・進捗申告・明示受領・正式保存通知・不明を区別します。新しく通信を実装した部品ではありません。

```text
既存の認可済み取得 → 受信済みJSON → signal_view.py → 表示用JSON
                                    （操作なし・本文なし）
```

- 既存ハーネスが保持する元イベントとの対応で詳細を正規に確認します。表示用aliasは実担当の宛先や承認証明ではありません。
- 正常時の追加指示も、障害時の回答も、正式な承認も、既存ハーネスの別の正規操作です。表示部品は読み取り専用のままです。任意の担当への実AI直通・実行中の介入や連続本番運用は別途受入が必要です。
- 同じ表示alias・種類・状態の再読は `DUPLICATE` と明示して残します。表示上の矛盾は `CONFLICT`、欠落、不明、入力元からの拒否は `INCOMPLETE` として示します。正常な空ページは仕事の完了を意味しません。
- **DUPLICATEは原文の一致や受信元の真正性を証明しません。** 同じevent ID・表示分類/状態のまま本文・報告詳細が異なる場合も同じ表示上の再読になります。原文の照合・認可は元の取得契約で行います。

## English: boundary and use

This optional projection normalizes already received local result envelopes into a body-free view of report kinds, explicit receipts, committed-result signals, and unknown states. It has no DD dependency, live adapter, storage access, command issuance, activation or authorization capability. A harness may provide equivalent envelopes itself; the projection does not validate their provenance. It can show signals for optional human intervention, but an authenticated original-body read, normal instruction, correlated response and formal approval are separate harness operations.

**DUPLICATE refers only to the projected signal**, not equality of the original body or authenticity of the supplied data. A conflicting projected state is shown as CONFLICT; an absent or refused input is not silently presented as successful completion. Maintain separate cursors and alias mappings in the consuming harness. This does not measure production performance, token use, actual identity or a live connector.

## Use the view / 表示部品の利用

Python 3.12+, standard library, no extra pip dependencies. Pass a JSON envelope into the process on stdin, then read its JSON stdout.

```sh
python -B signal_view.py
```

Example entirely local input, with a synthetic ID and no original text:

```json
{"feeds":[{"source":"peer_page","output":{"ok":true,"result":{"items":[{"kind":"FAILURE","event_id":"0000000000000000000000000000000000000000000000000000000000000001","cursor":1,"classification":"WORKER_REPORT_UNVERIFIED","receipt":null}],"next_cursor":1}}}]}
```

The result includes `schema: "direct-signal-view-v1"`, `view_only: true`, `status: "OBSERVED"`, and a signal row with `kind: "FAILURE"`, `state: "FAILURE_REPORTED"`, `occurrence: "NEW"`. This is a reported failure, not a verified business failure. Other inputs are documented through the tests in this directory.

## Reproduce / 再現

From this new stage directory:

```sh
python -B -c "import json,hashlib,pathlib; m=json.loads(pathlib.Path('SOURCE_SHA256.json').read_text(encoding='utf-8')); assert all(hashlib.sha256(pathlib.Path(n).read_bytes()).hexdigest()==v for n,v in m.items()); print('manifest:',len(m),'matched')"
python -B test_signal_view.py
```

This verifies the four fixed files and runs eight synthetic tests, including a separate stdio consumer. There is no requirement to call any service or to use real credentials or records.

To reproduce the existing B **synthetic fixture output** in a fresh evaluation directory with the sibling `../peer_reports/` stage, copy only the five already published fixture sources, then run the rehearsal:

```sh
python -B -c "import pathlib,shutil; d=pathlib.Path('fixture_source'); d.mkdir(); src=pathlib.Path('../peer_reports'); names=('direct_core.py','host_cli.py','peer_signals.py','canonical_reply.py','test_peer_signals.py'); [shutil.copyfile(src/n,d/n) for n in names]"
python -B rehearse_fixture.py
```

The rehearsal verifies the five frozen source hashes before generating temporary synthetic data. Expected summary: **4 input pages, 18 signal rows, 11 signal kinds, 7 duplicates, content or synthetic capability output false, live connections 0, view_only true**. Author and independent reproduction each passed 8/8 tests and the same fixture rehearsal; nine further independent synthetic view checks passed. These are different verification groups, not a measure of live work.

The `fixture_source/` directory is generated only for this rehearsal. It is not part of the display adapter or the release manifest; use a fresh directory rather than overwriting one. The ordinary display script does not use the fixture at all.

No new redistribution licence is granted; the licence remains unspecified.
