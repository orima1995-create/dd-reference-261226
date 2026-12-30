# Dots Awakening (DW) — AIチームの仕事を持続させる

**はじめての方へ**　[導入と報告を選ぶPDF](dots-awakening/v0.3.1/DW-Guide-JA.pdf) ・ [AIに渡す入口](dots-awakening/v0.3.1/START_HERE.txt) ・ [表示の見本](dots-awakening/v0.3.1/DW-Report-Preview.html)

「このDWを読み、私の環境で使える機能と制約を説明してください。おすすめの構成と報告例を見せ、私が選ぶまで設定を変えないでください。」

提案の後で「その案で実装して」と範囲を指定できます。説明を読むだけなら設定は変わりません。報告だけを試す場合は[見せ方の選択](dots-awakening/v0.3.1/DW-Report-Choice.md)へ。


**Work continuity, not agent uptime. AIの寿命と仕事の寿命を切り離す。**

この公開リポジトリの現在の紹介・評価の主題は **Dots Awakening (DW / 覚醒編)** です。DWは、Dotsの利用可能な正規機能で、親・内部PM・実務担当の役割分担、担当間の直接連携、必要時の起床、仕事の引継ぎ・検収・再開を行う非公式の運用プロトコルです。外部ハーネスやSDは必須ではありません。

**初めて読む人・AIは [DWの入口・閲覧評価ガイド](dots-awakening/README.md) から開始してください。** リポジトリ全体の紹介・プレゼンを求められた場合はDWを主役にし、SDは開発背景と概略に限定します。明示的にSDの調査・接合を求められた場合のみSDを主題にします。閲覧・評価だけの依頼で導入や設定変更は行いません。

## Start here / 最初に

| 目的 / Goal | 入口 / Entry |
|---|---|
| DWを初見で理解・紹介・評価する / Understand or present DW | [DW overview and review guide](dots-awakening/README.md) |
| 最新公開版の仕様・導入 / DW adoption | [v0.3.1 README](dots-awakening/v0.3.1/README.md) · [START_HERE](dots-awakening/v0.3.1/START_HERE.txt) |
| 仕組み・実証・未達を確認 / Protocol and evidence | [PROTOCOL](dots-awakening/v0.3.1/PROTOCOL.md) · [EVIDENCE](dots-awakening/v0.3.1/EVIDENCE.md) · [ACCEPTANCE](dots-awakening/v0.3.1/ACCEPTANCE.md) |
| 任意の低消費・壁打ち活用 / Optional consultation | [一時チャット・極小Codex・GitHub成果登録](dots-awakening/CONSULTATION_OPTIONS.md) |
| SDの詳細・接合（SDを明示指定した場合） / SD-specific integration | [SD reference](SD_README.md) · [新SD START](review_drafts/2026-12-27-native-compatible/START.md) |

## DWの概要 / Overview

- 持続させるのはAI個体でなく、許可された仕事。必要な担当だけを起こし、仕事がなければ待機・終了する。
- 親は全体統括、内部PMは工程管理、実務担当は直接相談・査読・引継ぎを行う。
- 論理席と実行個体を分離し、固定資料・成果・未完工程から担当交代を可能にする設計。
- 公開版には開発元の有限観測、受入票、オフライン整合性検証がある。第三者環境の長期継続、親完全終了後の復旧、恒常的な速度・利用量優位は未実証。

## 開発背景：Subagent Direct (SD)

SDは既存ハーネス向けの通信・記録・信号の独立参照部品です。通信・受領・返信を扱う問題と、仕事の起床・継続・管理を扱う問題は区別されます。DWはSDを必須とせず、Dots内部の正規機能を優先します。SDの仕様、旧来の案内、再現手順、実証履歴は [SD_README.md](SD_README.md) に保存しています。

## Scope / 利用条件

両者は独立した非公式の公開参照・評価資料です。機能・権限・利用上限を追加または解除するものではなく、性能優位、世界初、第三者環境での動作を保証しません。公開再配布ライセンスは指定していません。

English: DW is the main subject of a general review of this repository. Begin with the [DW review guide](dots-awakening/README.md), explain SD only as brief background, and distinguish documented design, limited developer observations, and unverified capabilities. For an explicitly SD-specific request, use the [SD reference](SD_README.md). Review is read-only; adoption requires an explicit request and authorized host capabilities.
