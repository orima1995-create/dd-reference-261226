# Dots Awakening (DW) v0.3.1 — Public reference preview

## まずAIに提案してもらう

[人間向けガイド・全6ページ](DW-Guide-JA.pdf) ｜ [AIの初回提案手順](FIRST_PRESENTATION.md) ｜ [表示の選択](DW-Report-Choice.md) ｜ [見本のHTML](DW-Report-Preview.html) ｜ [評価者用の試験票](DW-Report-Tests.md)

> このDWを読み、私の環境で使える機能と制約を説明してください。おすすめの構成と報告例を見せ、私が選ぶまで設定を変えないでください。

提案を見て「その案で実装して」「報告だけ」「見送り」と返せます。既存の報告内容と通知時機を保ったまま、普段は文章、比較は図と転送文にできます。HTMLはダウンロードしてブラウザで開く見本です。選択が自動でDotsへ送られることはありません。試験票は評価者用です。

本体 v0.3.1 に導入・報告ガイド 0.1 を追加した評価版です。実機での表示、永続設定、プログラム通知の実起床は個別検収です。

**Work continuity, not agent uptime.** AIの寿命と仕事の寿命を切り離す。

2026-12-30 / 非公式・独立したDots運用プロトコルの公開参照・評価版。本候補はインストーラーでもホスト改造でもない。利用可能な正規の担当間通信・起動・保存機能に限って実行する。外部ハーネス、外部制御プログラム、外部受信UIはDWの要件ではない。GitHubは今回の許可された記憶箱の実装例であり、直接通信の中継役ではない。

## 対象 / Who is this for?
個人開発者、個人研究者、専門趣味の愛好家、個人事業主、管理者など、複数工程の仕事をAIチームへ任せたい人。単発の質問や雑談が主な用途なら、組織化は必須ではない。
For people who want their Dot to coordinate multi-step work, retain project knowledge and hand work off between agents. This is a native workflow protocol, not a host extension or a guarantee of new capabilities.

**[START_HERE.txt](START_HERE.txt) を入口に、このディレクトリ一式をDotsへ渡して提案を依頼してください。** AI自身の導入・教育・検収・定着指示を収録しています。Read START_HERE first, then provide the complete pinned directory to your Dot.

## 導入
1. START_HERE.txt に従い、初回提案と選択を先に行い、選ばれた範囲の本体資料を読む。既存案件・権限・予算・停止条件・正規機能を確認。読み取りだけの場合は導入しない。
2. 人間→Lead→内部PMへ目的と許可を委任し、必要な実務担当だけを起動する。担当同士の通常相談・査読・引継ぎは直接行う。Leadは例外・全体判断・独立検収に集中する。
3. 本版の追加規則（下記）と ACCEPTANCE.md に従い、合意した有限の低リスク試験を実行する。対応しない機能はUNSUPPORTEDとし、成功を捏造しない。
4. 結果と固定記録を保存する。未担当READYがなくなれば終了・待機する。無条件の相互起床や利用上限回避は行わない。
5. python3 verify.py で配布物の同一性・合成PNG・固定文字列の指紋・記録数値の内部整合をオフライン確認できる。この検証は実機再試験ではない。

## 任意の報告トッピング / Optional reporting preferences
[REPORTING_OPTIONS.md](REPORTING_OPTIONS.md) に従い、導入時にユーザーが表示内容（棚卸し・ロードマップ・進捗/配置・着手中案件の拡大）と通知タイミング（要求時・有意な進捗・実起床/再開・指定間隔）を別々に選べます。既存設定を優先し、未選択なら新たな通知は設定しません。実績と予定を区別する原則は全報告に適用。自動報告の実装は含まれず、正式機能の可否と実機検収が別途必要です。Optional views and report triggers are user preferences, not required features or a scheduler implementation.

## 追加規則：記憶箱と担当交代
案件ID、工程ID、成果条件、許可、現状、未完工程、阻害・再開条件、担当世代、根拠原本を一つの案件記録に結び付ける。ファイル参照には保存先、変更不能な版（Git commit等）、path、media type、取得した実バイト数、SHA-256を用いる。Git blob指紋は対象がJSON等の容器なら原画像指紋と区別する。形式変換・抽出・翻訳は別の派生物として記録する。
先任は後任へ案件参照と未完工程だけ渡す。独立査読では先任の画像説明・結論を先に渡さず、後任が原本を独立取得して観察結果を固定した後に比較する。原本取得不可ならHOLD/UNSUPPORTED。同一バイトでも認識一致を仮定しない。権限を引き継いだとは主張しない。個人資料は明示的許可とアクセス制御を確認。
初回起床・最終監査は途中本文中継と別計上。親の一時中断と完全終了は別。仕事継続とトークンゼロ・無限稼働は別。大容量、直接添付、長期間の復旧は未検収。

## ファイル
- START_HERE.txt: 人間とAIの導入入口（日本語・英語の案内）。
- PROTOCOL.md: v0.2の導入・運用規約を継承した基礎仕様（本READMEの追加規則が優先）。
- REPORTING_OPTIONS.md: 任意の報告設定と追加検収（DW本体とは独立）。
- ACCEPTANCE.md: 新規環境向け空欄受入票。過去実績を転記して合格にしない。
- EVIDENCE.md / observations.json: 開発元の匿名化された有限観測と限界。第三者のホストログによる認証ではない。
- fixture.json: 合成PNG原本（base64）。
- verify.py / MANIFEST.sha256: オフライン検証とパッケージ内ファイル指紋。
公開参照・評価用。公開再配布ライセンスは指定していません。公式製品・世界初・恒常高速化・利用上限解除を主張しません。第三者環境での一括導入・長期復元・大容量引継ぎは未検収です。
