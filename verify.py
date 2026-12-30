#!/usr/bin/env python3
"""Offline integrity only; no network, agent calls, or host changes."""
from pathlib import Path
import base64, binascii, hashlib, json, struct, zlib
from decimal import Decimal
ROOT=Path(__file__).resolve().parent
def require(condition, label):
    if not condition:
        raise SystemExit("FAIL: "+label)
def sha(b): return hashlib.sha256(b).hexdigest()
def gitblob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
require(sha(b"abc")=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","SHA-256 self-test")
expected={
    'ACCEPTANCE.md',
    'ACTIVITY.md',
    'CONSULTATION_OPTIONS.md',
    'DW-Guide-JA.pdf',
    'DW-routing.png',
    'DW-activity.png',
    'work-check/README.md',
    'work-check/example.json',
    'work-check/decide.cjs',
    'work-check/test.cjs',

    'DW-selection.png',
    'program-wake/check_selection.py',
    'DW-Report-Choice.md',
    'DW-Report-Preview.html',
    'DW-Report-Tests.md',
    'EVIDENCE.md',
    'FIRST_PRESENTATION.md',
    'MAINTENANCE.md',
    'PROTOCOL.md',
    'README.md',
    'REPORTING_OPTIONS.md',
    'START_HERE.txt',
    'fixture.json',
    'observations.json',
    'program-wake/.gitignore',
    'program-wake/README.md',
    'program-wake/activity-summary.js',
    'program-wake/controller.py',
    'program-wake/test_controller.py',
    'program-wake/test_exclusive.py',
    'verify.py'
}
names=set()
for line in (ROOT/"MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
    h,n=line.split("  ",1)
    require(n in expected and n not in names,"manifest name")
    names.add(n)
    require(sha((ROOT/n).read_bytes())==h,n)
require(names==expected,"manifest coverage")
# The public README is the worked six-section presentation. The short
# FIRST_PRESENTATION and START_HERE documents deliberately have different roles.
doc="README.md"
msg=(ROOT/doc).read_text(encoding="utf-8")
sections = ['## 1. Dotsでできること', '## 2. DAで仕事をどう進めるか', '## 3. プログラムに任せられること', '## 4. 進捗をどう知らせるか', '## 5. 見せ方だけ変える', '## 6. 必要なものを選ぶ']
def ordered(msg, terms, label):
    positions=[msg.find(t) for t in terms]
    require(min(positions)>=0 and all(l<r for l,r in zip(positions,positions[1:])),label)
    return positions
def contains(msg, terms, label):
    for term in terms: require(term in msg,label+" missing "+term)
positions=ordered(msg,sections,doc+" presentation order")
require(all(msg.find(k)>positions[-1] for k in ("報告だけ", "分担と報告", "見送り")),doc+" choices after examples")
evidence_at=msg.find("## 別の検証：開発元で確認できたこと")
require(positions[4]<evidence_at<positions[5],doc+" worked example before separate evidence")
team=msg[positions[1]:positions[2]]
automation=msg[positions[2]:positions[3]]
human=msg[positions[3]:evidence_at]
evidence=msg[evidence_at:positions[5]]
contains(team,("親集中型","固定の直列型","メッシュ型","原本","往復料金","最新時刻表","固定","DW-routing.png"),doc+" communication comparison")
contains(automation,("新着","重複","候補の判定と通知まで","取得失敗"),doc+" selection scope")
contains(human,("一覧","新着","最新時刻表待ち","5,400円","4,600円","800円","20分","10:30","10:50","予約・購入はしていません"),doc+" worked example")
contains(msg[:evidence_at],("水族館","2人","11時","6,000円","金曜","土曜"),doc+" scenario conditions")
timeline_at=human.find("| 金曜の調査時計 |")
require(timeline_at>=0,doc+" timeline table")
ordered(human[timeline_at:],("19:00","20:00","20:30","21:00","21:10"),doc+" single timeline")
contains(human,("2/5","3/5","5/5","1/2","2/2"),doc+" independently counted steps and routes")
require(not any(k in msg[:evidence_at] for k in ("北社","南社","東社","送料")),doc+" stale company case in main story")
contains(evidence,("合成試験（通知候補と残作業の判定）","実測（担当間連携と作業）","24回","処理済み18回","重複３回","通知候補","費用","15組","５組","２組","０回","42件","work-check/README.md","DW-selection.png"),doc+" separate evidence")
contains(msg,("報告だけ","分担と報告","プログラム通知","見送り"),doc+" choices")
contains(human,("DW-activity.png","正常待機","取得異常","手動","ズーム"),doc+" reporting views")
contains(msg,("全19ページ","PDFの8ページ","work-check/README.md"),doc+" reader guide")
# FIRST_PRESENTATION is now the sole initial explanation guide, not a
# duplicate of the six sections. Preserve equivalent order/scope checks.
doc="FIRST_PRESENTATION.md"
msg=(ROOT/doc).read_text(encoding="utf-8")
positions=ordered(msg,("## 1. 冒頭から判断まで、理解を段階的に深める","## 2. 一つの利用例（架空）","## 3. 詳細を求められたら根拠と具体物を出す","## 4. 最終出力と導入"),doc+" presentation order")
ordered(msg[positions[0]:positions[1]],("キャッチコピー","そもそも何か","なぜ必要か","どう変わるか","実際に使うとどうなるか"),doc+" explanation order")
intro=msg[positions[0]:positions[1]]
contains(intro,("導入の大前提（必須、初回に明示）","6.2 Astra Ultra","6.3 Astra","報告のみは変更しない","初回プレゼンでは必ず"),doc+" required SA baseline in initial presentation")
contains(intro,("親集中","固定直列","メッシュ","任意相手","観測","未確認","架空","権限"),doc+" explanation boundaries")
example=msg[positions[1]:positions[2]]
contains(example,("水族館","2人","11時","6,000円","金曜","土曜","5,400円","4,600円","10:30","10:50","800円","20分","時刻表待ち","バスの到着条件だけ保留","交通担当","料金担当","固定版原本","Activity","新着","2/5","3/5","5/5","1/2","2/2","予約・購入はしていません"),doc+" worked example")
ordered(example,("19:00","19:05","20:00","20:30","21:00","21:10","別の検証","最後に必要なものだけ選ぶ"),doc+" single timeline and evidence boundary")
evidence_at=example.find("別の検証")
require(evidence_at>0 and not any(k in example[:evidence_at] for k in ("北社","南社","東社","送料")),doc+" stale company case in main story")
contains(example[evidence_at:],("24回","候補3","処理済18","重複3","費用","未実証","42件","報告のみ","本体＋報告","プログラム通知","本体のみ","見送り","明示された選択までは変更しない"),doc+" evidence and options")
contains(example,("手動","実着手後","V4","20→12秒","16→36秒","人の指摘"),doc+" observations")
contains(msg,("15組中5","固定外2は内数","親本文中継0","開発元の結果は導入先の保証ではない","取得不能箇所は明記","未選択部分を変更しない"),doc+" scope")
# START_HERE routes the initial proposal and the authorized adoption path.
doc="START_HERE.txt"
msg=(ROOT/doc).read_text(encoding="utf-8")
ordered(msg,("【人間向け / For users】","【AI向け / For the adopting AI】","FIRST_PRESENTATION.md を初回説明の唯一の手順","1. 本体選択時は","2. 現在の正規機能","2a. 報告トッピング:","2b. 任意の入口補助","3. Leadと内部PMの役割","4. 既に許可された低リスクの実案件","4a. 直通","5. ACCEPTANCE.mdのT01〜T20","6. 成立した運用だけ","7. 導入結果を"),doc+" adoption order")
contains(msg,("選択・許可がない限り設定変更なし","既存設定と案件を保全","選択済みの内容を再質問しない","未回答で本体導入を止めない","ユーザーの同意範囲で","開発元の実績を自環境の合格に転記しない","許可済みの永続記録","停止理由","既存の指示・選択済み報告・権限を置き換えない","本人が明示選択し許可","既存設定・権限を維持し","全案件の棚卸し","必要な配員・再配員","実着手確認","独立して進められる案件は継続","不要な起床・重複配員","完成時は成果物・検収・参照先を固定してActivityを更新し","確認待ちのリマインドは選択済み方式と既存の許可範囲に従う"),doc+" consent and adoption boundaries")
for model_doc in ("README.md","START_HERE.txt","FIRST_PRESENTATION.md","PROTOCOL.md","ACCEPTANCE.md","EVIDENCE.md"):
    contains((ROOT/model_doc).read_text(encoding="utf-8"),("6.2 Astra Ultra","6.3 Astra"),model_doc+" SA model baseline")
# Guard the corrected direction in both reader-facing evidence statements.
contains((ROOT/"README.md").read_text(encoding="utf-8"),("Aが16→36秒と増え、Bが20→12秒と減りました",),"README comparison directions")
contains((ROOT/"EVIDENCE.md").read_text(encoding="utf-8"),("Aの受渡は親経由16→直通36秒（増加）、Bは親経由20→直通12秒（減少）",),"EVIDENCE comparison directions")
require("https://github.com/orima1995-create/dd-reference-261226/tree/dots-awakening-standalone" in (ROOT/"README.md").read_text(encoding="utf-8"), "distribution URL")
o=json.loads((ROOT/"observations.json").read_bytes())
for v in o["vectors"]:
    require(sha(v["text"].encode("utf-8"))==v["sha256"],v["id"])
raw=(ROOT/"fixture.json").read_bytes()
f=json.loads(raw); im=o["image"]
require(gitblob(raw)==im["fixture_git_blob"],"fixture JSON Git blob")
b=base64.b64decode(f["image_base64"],validate=True)
require(len(b)==f["byte_length"]==im["bytes"] and sha(b)==im["sha256"],"PNG length and SHA-256")
require(b[:8]==b"\x89PNG\r\n\x1a\n","PNG signature")
pos=8; data=[]; types=[]
while pos<len(b):
    n=struct.unpack(">I",b[pos:pos+4])[0]
    typ=b[pos+4:pos+8]; payload=b[pos+8:pos+8+n]
    require(pos+12+n<=len(b),"chunk bounds")
    require(binascii.crc32(typ+payload)==struct.unpack(">I",b[pos+8+n:pos+12+n])[0],"CRC "+typ.decode())
    types.append(typ)
    if typ==b"IHDR":
        require(struct.unpack(">IIBBBBB",payload)==(32,32,8,2,0,0,0),"IHDR")
    if typ==b"IDAT": data.append(payload)
    pos+=12+n
require(types==[b"IHDR",b"IDAT",b"IEND"] and pos==len(b),"chunk order")
px=zlib.decompress(b"".join(data))
require(len(px)==32*97 and all(px[y*97]==0 for y in range(32)),"scanlines")
corners=[list(px[y*97+1+x*3:y*97+4+x*3]) for x,y in [(0,0),(31,0),(0,31),(31,31)]]
require(corners==im["corners"],"RGB corners")
def sec(s):
    h,m,s=s.split(":")
    return Decimal(h)*3600+Decimal(m)*60+Decimal(s)
for mode in ("warm","cold"):
    c=o["chain"][mode]
    require(sec(c["receive"])-sec(c["send"])==Decimal(c["seconds"]),mode+" interval")
require(sec(im["successor_read"])-sec(im["first_read"])==Decimal(str(im["read_interval_seconds"])),"read interval")
require(sec(im["successor_display"])-sec(im["successor_read"])==Decimal(str(im["display_interval_seconds"])),"display interval")
print(f"PASS: manifest {len(names)}/{len(expected)}, chain vectors 4/4, PNG SHA-256 / CRC / RGB, recorded time arithmetic")
print("NOT TESTED: comprehension by a new reader, historical host events, agent execution, long-term operation, publication rights")
