# Dots Awakening (DW) v0.3.1 — Public reference preview

**Work continuity, not agent uptime.** AIの寿命と仕事の寿命を切り離す。

2026-12-30 / 非公式・独立したDots運用プロトコルの公開参照・評価版。本候補はインストーラーでもホスト改造でもない。利用可能な正規の担当間通信・起動・保存機能に限って実行する。外部ハーネス、外部制御プログラム、外部受信UIはDWの要件ではない。GitHubは今回の許可された記憶箱の実装例であり、直接通信の中継役ではない。

## 独立した配布物 / Standalone package
このディレクトリ内の10ファイルだけで導入・教育・検収の仕様が完結します。別のプロジェクトや外部ハーネスへの接続は不要です。検証用データの過去の試験IDは原記録との同一性のため保持しており、依存関係ではありません。

## 開発経緯 / Development history

**仕事の寿命を全うさせる管理体系 → 親AIの管理限界 → SD → DD → Dots内部の既存機能の発見 → DW**

1. **出発点 — 仕事を全うさせるAI組織:** AI個体を長く動かすことではなく、目的・工程・担当・検収・引継ぎを管理し、担当が交代しても仕事が完成または正当な停止に至るまで継続できる組織を目指した。
2. **管理上の障害:** 親AIが担当間の相談・伝言・進捗回収まで一手に担う構造では、管理の負担が集中する。そこで実務担当（SA）が必要な相手と直接連携できる通信の仕組みを考えた。
3. **SD:** この管理体系を成立させるため、担当間の直接通信・記録・信号を扱う基盤を開発した。通信そのものが最終目的ではない。
4. **DD:** その構想をDots向けに最適化し、外部から連携・制御する方法を試みたが、目指した接合は当時成立しなかった。
5. **発見と転換 — DW:** 外部基盤で実現しようとしていた担当間直接通信・再開の一部が、開発元のDots環境では既存の正規機能で実現可能だと分かった。そこで元の管理体系と確認できた内部機能を組み合わせ、外部ハーネスを要件としないDots Awakeningを体系化した。

DWの中核思想は、通信基盤を作る途中で初めて生まれたものではない。最初からの目的である「仕事の寿命を全うさせる」を実現するため、手段を外部基盤から内部運用へ転換したものである。

これは開発の歴史であり、製品の依存関係ではない。DWの導入にSD・DDは不要。内部機能の利用可否は環境ごとに確認し、旧成果物の実績をDWの検収に合算しない。

The original goal was to organize AI work so that it could continue to a valid conclusion despite agent turnover. Parent-agent management and message relaying became a bottleneck. SD was developed as a communication foundation for this management model; DD pursued Dots-specific integration, which did not succeed as intended at the time. The developer then observed that some of the desired peer communication and resumption capabilities were already available natively in the developer's Dots environment. DW brought those capabilities together with the original management model. This is a change of means, not a change of the original purpose or a dependency chain. DW requires neither SD nor DD.

## 対象 / Who is this for?
個人開発者、個人研究者、専門趣味の愛好家、個人事業主、管理者など、複数工程の仕事をAIチームへ任せたい人。単発の質問や雑談が主な用途なら、組織化は必須ではない。
For people who want their Dot to coordinate multi-step work, retain project knowledge and hand work off between agents. This is a native workflow protocol, not a host extension or a guarantee of new capabilities.

**[START_HERE.txt](START_HERE.txt) を入口に、このディレクトリ一式をDotsへ渡して導入を依頼してください。** AI自身の導入・教育・検収・定着指示を収録しています。Read START_HERE first, then provide the complete pinned directory to your Dot.

## 導入
1. START_HERE.txt に従い、README.md と PROTOCOL.md を含む全ファイルを読む。既存案件・権限・予算・停止条件・正規機能を確認。読み取りだけの場合は導入しない。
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
