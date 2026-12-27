"""Verify and execute the entirely local optional fixture stage."""
import hashlib,json,pathlib,re,shutil,subprocess,sys,tempfile

ROOT=pathlib.Path(__file__).resolve().parent
SUITES={
 'test_local_host.py':11,'test_history.py':3,'test_restart.py':4,'test_offline.py':1,
 'test_approval.py':6,'test_approval_scope.py':1,'test_canonical_reply.py':12,
 'test_peer_signals.py':15,'test_common_v2.py':6,'test_managed_epoch_v3.py':4,
 'test_managed_registry_v4.py':3,
}

def main():
    manifest=json.loads((ROOT/'SOURCE_SHA256.json').read_text(encoding='utf-8'))
    actual={p.name for p in ROOT.iterdir() if p.is_file()}
    if set(manifest)!=(actual-{'SOURCE_SHA256.json'}) or any(not p.is_file() for p in ROOT.iterdir()):
        raise SystemExit('manifest file set mismatch')
    for name,digest in manifest.items():
        if pathlib.Path(name).name!=name or not re.fullmatch('[0-9a-f]{64}',digest):
            raise SystemExit('manifest format error')
        p=ROOT/name
        if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            raise SystemExit('manifest hash mismatch: '+name)
    print('Manifest: %d/%d files matched'%(len(manifest),len(manifest)),flush=True)
    count=0
    with tempfile.TemporaryDirectory(prefix='direct-peer-stage-') as raw:
        dst=pathlib.Path(raw)
        for name in manifest:
            shutil.copyfile(ROOT/name,dst/name)
        for name,expected in SUITES.items():
            p=subprocess.run([sys.executable,'-B',name],cwd=dst,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',timeout=120)
            match=re.search(r'Ran (\d+) tests? in',p.stdout)
            ok=p.returncode==0 and match is not None and int(match.group(1))==expected
            print('%s: %s (%d test cases)'%(name,'PASS' if ok else 'FAIL',expected),flush=True)
            if not ok:
                print(p.stdout)
                raise SystemExit(1)
            count+=expected
    print('Synthetic tests: %d/%d passed; no external connector or live AI'%(count,sum(SUITES.values())),flush=True)
if __name__=='__main__':
    main()
