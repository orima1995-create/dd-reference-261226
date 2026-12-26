"""A one-request local fixture example. No Dots connection, runtime wake or real credentials."""
from pathlib import Path
import json
import secrets
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from direct_core import Direct, Scope
from host_cli import LocalPort

def illustrative_worker(body):
    # Replace only in your own authorized adapter. No AI call is made in this demo.
    assert body == "What is 2 + 3?"
    return "5"

with tempfile.TemporaryDirectory(prefix="fixture-b-host-") as directory:
    path = Path(directory).resolve() / "b-host.sqlite3"
    owner, worker = secrets.token_hex(24), secrets.token_hex(24)
    scope = Scope("local-demo", "worker-a", 1, 0)
    port = LocalPort.create(path, owner, worker, scope)
    core = Direct(port)
    rid = "demo-request-01"

    try:
        sent = core.send(owner, scope, rid, "What is 2 + 3?", int(time.time()))
        assert sent["delivery"] == "SAVED"
        notification = port.next(worker, scope, 0)
        assert notification == {"request_id": rid}
        claimed = core.claim(worker, scope, rid, notification, int(time.time()))
        result = illustrative_worker(claimed["body"])
        saved = core.reply(worker, scope, rid, "reply-demo-request-01", claimed["attempt"], result, int(time.time()))
        observation = core.observation(owner, scope, rid, int(time.time()))
        assert saved == {"stored": True, "duplicate": False}
        assert observation["work"] == "REPLIED"
        print(json.dumps({"scope": "synthetic one-request example", "notification": notification,
                          "claimed": True, "answer": result, "saved": saved["stored"],
                          "state": observation["work"], "actual_ai": False}, indent=2))
    finally:
        port.stop(owner, scope)
