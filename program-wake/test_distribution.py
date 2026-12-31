import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class Distribution(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/"release"
        source = Path(__file__).resolve().parents[1]
        self.root.mkdir()
        for name in ("program-wake","work-check"):
            (self.root/name).mkdir()
        for folder in ("","program-wake","work-check"):
            for path in (source/folder).iterdir():
                if path.suffix in {".py",".md",".js",".cjs",".png",".pdf",".html",".txt",".sha256"} or path.name in {
                    "fixture.json","observations.json","example.json",".gitignore"}:
                    if path.is_file() and not path.is_symlink():
                        shutil.copyfile(path,self.root/folder/path.name)

    def verify(self,ok=False):
        r = subprocess.run([sys.executable,"-B","verify.py"],cwd=self.root,
                           capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(r.returncode,0 if ok else 1,r.stderr)
        if not ok:
            self.assertTrue(r.stderr.startswith("FAIL:"),r.stderr)

    def test_inventory(self):
        git = self.root/".git"
        git.mkdir()
        (git/"HEAD").write_text("ref: refs/heads/main")
        self.verify(True)
        extra = self.root/"program-wake"/"extra"
        extra.touch()
        self.verify()
        extra.unlink()
        (self.root/"fixture.json").unlink()
        self.verify()

    def test_link(self):
        path = self.root/"extra"
        try:
            path.symlink_to("fixture.json")
        except OSError:
            self.skipTest("symlinks unavailable")
        self.verify()

    def test_bad_manifest(self):
        (self.root/"MANIFEST.sha256").write_bytes(b"bad")
        self.verify()

    def test_static_regressions_even_after_rehash(self):
        manifest = self.root/"MANIFEST.sha256"
        original = manifest.read_text()
        for doc,term in [("README.md","普通のDots"),("README.md","@rimacroissant"),
                         ("README.md","2026年12月16日"),("README.md","その後に必要なトッピング"),
                         ("FIRST_PRESENTATION.md","まず開発元の実運用"),
                         ("START_HERE.txt","合成試験は補足へ")]:
            with self.subTest(term=term):
                p = self.root/doc
                data = p.read_bytes()
                self.assertIn(term.encode(),data)
                p.write_bytes(data.replace(term.encode(),b"OLD"))
                manifest.write_bytes(original.replace(hashlib.sha256(data).hexdigest(),
                    hashlib.sha256(p.read_bytes()).hexdigest()).encode())
                self.verify()
                p.write_bytes(data)
                manifest.write_bytes(original.encode())
