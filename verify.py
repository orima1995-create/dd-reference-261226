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
for doc in ("README.md", "FIRST_PRESENTATION.md", "START_HERE.txt"):
    msg=(ROOT/doc).read_text(encoding="utf-8")
    sections = ['## 1. Dotsでできること', '## 2. DWで仕事をどう進めるか', '## 3. プログラムに任せられること', '## 4. 進捗をどう知らせるか', '## 5. 見せ方だけ変える', '## 6. 必要なものを選ぶ']
    positions = [msg.find(section) for section in sections]
    require(min(positions) >= 0 and positions == sorted(positions), doc+" presentation order")
    require(all(msg.find(k)>positions[-1] for k in ("報告だけ", "分担と報告", "見送り")), doc+" choices after examples")
    team=msg[positions[1]:positions[2]]
    automation=msg[positions[2]:positions[3]]
    for concept in ("親集中型","固定の直列型","メッシュ型","原本","送料","固定","DW-routing.png"):
        require(concept in team, doc+" missing communication comparison: "+concept)
    for concept in ("合成","24回","通知候補","費用"):
        require(concept in automation, doc+" missing selection scope: "+concept)
    human=msg[positions[3]:positions[5]]
    for concept in ("一覧","新着","送料","3,500円","42,500円","発注"):
        require(concept in human,doc+" missing worked example: "+concept)
    if doc!="START_HERE.txt":
        for concept in ("15組","５組","２組","０回"):
            require(concept in team, doc+" missing observation: "+concept)
        require("DW-selection.png" in automation,doc+" missing selection figure")
    for item in ("報告だけ","分担と報告","プログラム通知","見送り"):
        require(item in msg, doc+" "+item)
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
