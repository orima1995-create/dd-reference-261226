"""Verify entire staged release, run synthetic acceptance. No installation or native activation."""
import hashlib,json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parent
manifest=json.loads((root/'PACKAGE_SHA256.json').read_text(encoding='utf-8-sig'))
def verify():
 for n,h in manifest.items():
  p=root/n
  if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest().upper()!=h:raise SystemExit('package hash mismatch')
verify()
for cwd,args in [(root,['-m','unittest','test_pacing_observer']),(root/'Pacing',['-m','unittest','test_pacing_engine']),(root/'UI',['make_reports.py']),(root,['demo_observer.py']),(root/'B-release',['reproduce.py'])]:
 r=subprocess.run([sys.executable,'-B',*args],cwd=cwd)
 if r.returncode:raise SystemExit(r.returncode)
verify();print(json.dumps({'source_verified':len(manifest),'production':False,'native':False,'observer_default_off':True}))
