# Dots Awakening（DW）｜担当が替わっても、進めたところから仕事を引き継ぐ

**[配布先はこのページで固定](https://github.com/orima1995-create/dd-reference-261226/tree/dots-awakening-standalone)**　｜　[一式をZIPで取得](https://github.com/orima1995-create/dd-reference-261226/archive/refs/heads/dots-awakening-standalone.zip)　｜　[図解PDF](DW-Guide-JA.pdf)　｜　[AIの入口](START_HERE.txt)

資料が届くたびに担当へ転送する。別の人に頼み直すたびに調査の経緯を説明する。DWは、こうした手間を減らすために、Dotsで使える機能を組み合わせて分担・確認・引き継ぎを進める手順です。設定を自動で変更するインストーラーではありません。

**初めてなら、このURLと次の一文をAIに渡してください。**

> 私の仕事を例に、DWで誰が何を引き受けるか、使える機能と未確認の点、報告例、プログラム通知を含む選択肢をチャットで説明してください。私が選ぶまで設定は変えないでください。

## どこまで任せたいですか

| 選択 | 変わること | 必要なもの・限界 |
|---|---|---|
| A　[報告だけ](DW-Report-Choice.md) | 今の担当のまま、短文・図・転送用の全文を使い分ける | 画面表示とコピーは端末ごとに確認 |
| B　[分担と報告](PROTOCOL.md) | 進行役が仕事を分け、担当が直接相談。交代時は後任が原資料から再開 | 担当枠・記録先が必要。利用量が増える場合もある |
| C　[Bにプログラム通知を追加](program-wake/README.md) | 台帳から書き出した候補をプログラムで絞り、必要な通知をAndoに送る | 実行端末、専用登録、宛先、許可が必要。常駐・定期化・返信照合は別設定 |
| 見送り | 説明だけ受け取る | 設定・担当・通知を変えない |

一度の転送ならA、繰り返す照合ならBから。新着確認の負担が大きく、送信先を管理できるならCも候補です。**「Bで実装して。普段は短文、比較は図と全文。通知は今のまま」**のように返せます。選択済みの部分を聞き直しません。権限や費用の変更、未承認の外部送信は別に確認します。

## 調査の途中で資料が届かなくなったら

1. 人が納品条件を決め、統括が全体判断、進行役が配員と回収を担当します。資料担当は査読担当に直接確認を頼み、統括による毎回の伝言を省きます。
2. 3資料のうち1件が未着なら、その照合と最終確定を待ち、残る2件は進めます。**担当が休んでいても、独立した工程が進んでいれば正常**です。進められる工程に担当がいない場合は再配置します。全件に正当な待ち理由があれば待機します。
3. 交代時は、同じ役割の後任が原資料の固定版・未完工程・再開条件を読みます。先任の結論を見る前に自分の観察を残し、後から突き合わせます。内部記憶や権限は自動移転しません。
4. 報告例（架空）「3件中2件を照合済み。最終確定は資料C待ちです。到着後は査読担当が照合します。今は利用者の作業はありません。」

[Activityの一覧](ACTIVITY.md) は状態と次の確認予定、チャットは意味のある変化を伝えます。登録件数と実働人数は別です。報告の[内容と時機](REPORTING_OPTIONS.md)を変えずに見せ方だけ変更できます。[HTML見本](DW-Report-Preview.html)はダウンロードしてブラウザで開きます。設定には自動反映されません。

## 実際にどこまで動いたか

開発元の限定観測です。導入先では改めて確かめます。[条件・失敗例・数値の原表](EVIDENCE.md)

- 6席を使った実務で再配置3回、親の途中本文中継0回。初回の指示や最終確認は残ります。
- 2案件の総時間は101→85秒、43→35秒。一方、受け渡しは16→36秒、12→20秒と延びました。計測条件にも差があり、短縮の原因や恒常的な優位は確定できません。
- 開発元で独立プログラムの通知1件から受信・短い作業・元の会話への返信・完了記録を確認。親は別の仕事で活動中でした。
- 別の試験で、予定時刻に引き継ぎ記録から未完の仕事を1件再開し、成果を保存しました。親や進行役の完全終了は観測できていません。**完全終了後の復元、無人での長期継続、消費削減率は未確認**です。通知が届くだけでは業務完了になりません。

## 導入を担当するAIへ

[初回提案](FIRST_PRESENTATION.md)では、上の4つの選択と具体例、実証限界、返答例をチャット本文で先に示してください。URLの紹介だけなら変更せず終了します。説明に必要な資料だけ読めた場合は、その範囲を明記してください。

実装を頼まれたら、既存の役割・記録・設定を保全し、選択範囲の手順を教え、小さな課題で試します。進行役が目標分解、依存判断、代替実行、証拠と納品、継続管理、再統合を行えるかを確認します。難しい判断や失敗が繰り返される仕事では、着手前に計画の弱点を探し、提出前に別の人が根拠と分かりやすさを確認します。失敗した例は次回のチェックに使います。[受入票](ACCEPTANCE.md)に自分の環境で得た証拠を残し、再開時に読み戻せる範囲だけ定着とします。未対応・未確認・未選択は区別してください。

GitHubの一覧を開けない場合は[同じREADMEのテキスト](https://raw.githubusercontent.com/orima1995-create/dd-reference-261226/dots-awakening-standalone/README.md)を使えます。取得したコミットを固定して検証し、異なる時点のファイルを混ぜないでください。

配布場所を更新ごとに変えません。履歴はコミットで追跡します。[更新と検証の手順](MAINTENANCE.md) ・ [任意の外部相談](CONSULTATION_OPTIONS.md) ・ [評価者専用の試験票](DW-Report-Tests.md)

本体仕様 v0.3.1 ／ 報告ガイド 0.1 ／ 2026-12-30　非公式の公開評価版。PDFの版番号は資料の識別用です。


## 開発経緯 / Development history

**仕事の寿命を全うさせる管理体系が原点。通信基盤と担当継承方式は、それぞれ異なる障害を解決するために生まれた。**

### 通信・管理の発展

1. **出発点 — 固定担当制のAI組織:** 目的・工程・担当・検収を管理して仕事を全うさせる組織を目指した。当初は担当の交代を前提にせず、担当IDを固定し、同じ担当が仕事を継続する構想だった。
2. **管理上の障害:** 親AIに担当間の相談・伝言・進捗回収が集中したため、実務担当（SA）同士で直接連携する仕組みを考えた。
3. **SD:** この管理体系を成立させるための担当間通信・記録・信号の基盤を開発。通信そのものが最終目的ではない。
4. **DD:** Dots向けの最適化を試みたが、外部からの目指した接合は当時成立しなかった。
5. **DW:** 求めていた担当間通信・再開の一部が、開発元のDots環境では既存の正規機能で実現できると分かった。元の管理体系と確認できた内部機能を組み合わせ、外部ハーネス不要の運用プロトコルに発展した。

### 固定担当から仕事の継承へ

別の障害として、同一の担当個体を維持し続けることが困難になった。そこで固定する対象を担当個体のIDから論理席・役割・案件記録へ転換した。実行担当は交代でき、新しい担当は記録・未完工程・原本参照から仕事を継承する。これは最初からの前提ではなく、固定担当制の限界への後発の解決策である。担当間通信の問題と、担当個体の継続性の問題は区別する。

仕事の完遂という目的は一貫している。DWは現在のこれらの設計をまとめたものであり、SD・DDを必要としない。内部機能の利用可否は環境ごとに確認し、旧成果物の実績をDWの検収に合算しない。

The original goal was to manage work to a valid conclusion, initially through stable agent identities and fixed assignments, not agent turnover. Parent-agent relaying became a bottleneck, leading to SD as a communication foundation, followed by DD's attempted Dots integration. The developer subsequently observed that some desired capabilities were available natively in the developer's Dots environment, leading to DW. Separately, sustaining the same agent identity became impractical, so the design shifted to persistent logical roles and work records with replaceable executing agents. Agent turnover was a later solution, not an original assumption. These are distinct design problems. DW requires neither SD nor DD.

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
