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
names=set()
for line in (ROOT/"MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
    h,n=line.split("  ",1)
    require(n not in names and Path(n).name==n and n!="MANIFEST.sha256","manifest name")
    names.add(n)
    require(sha((ROOT/n).read_bytes())==h,n)
require(names=={"REPORTING_OPTIONS.md","START_HERE.txt","README.md","PROTOCOL.md","ACCEPTANCE.md","EVIDENCE.md","observations.json","fixture.json","verify.py","DW-Guide-JA.pdf","DW-Report-Choice.md","DW-Report-Preview.html","DW-Report-Tests.md","FIRST_PRESENTATION.md"},"manifest coverage")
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
print("PASS: manifest 14/14, chain vectors 4/4, PNG SHA-256 / CRC / RGB, recorded time arithmetic")
print("NOT TESTED: historical host events, agent execution, long-term operation, publication rights")
