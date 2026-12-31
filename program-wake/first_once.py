"""Single local approval. No retries, no scheduler, no changes to controller."""
import argparse
import hashlib
import json
import sys
import tempfile
import time
from pathlib import Path

import controller


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError
    return obj


def check(condition):
    if not condition:
        raise ValueError


def read(path):
    check(path.is_file() and not path.is_symlink() and path.stat().st_nlink == 1)
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    check(type(data) is dict)
    return data


def validate(args, state):
    q = read(Path(args.queue))
    check(set(q) == {"items"} and type(q["items"]) is list and len(q["items"]) == 1)
    row = q["items"][0]
    check(type(row) is dict and set(row) == {
        "id", "revision", "member_id", "kind", "title", "status", "expires_at"})
    for key in ("id", "revision", "member_id", "title"):
        val = row[key]
        check(type(val) is str and val and val == val.strip() and val.isprintable())
    check((row["id"], row["revision"], row["member_id"]) ==
          (args.id, args.revision, args.member_id))
    check(read(state) == {"recipient": args.member_id})
    check(type(row["expires_at"]) is int and time.time() < row["expires_at"] <= 253402300799)
    check(controller.decide([row], {}, time.time())[0] == [row])
    payload = json.dumps(q, sort_keys=True, separators=(",", ":"))
    binding = json.dumps(["first-v1", str(state.resolve()), payload])
    return payload, hashlib.sha256(binding.encode()).hexdigest()


def main(argv=None):
    p = argparse.ArgumentParser(allow_abbrev=False)
    for field in ("queue", "state", "id", "revision", "member-id"):
        p.add_argument("--" + field, required=True)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--approved-once", metavar="REVIEWED_SHA256")
    args = p.parse_args(argv)
    state = Path(args.state)
    lock = Path(str(state.resolve()) + ".lock")
    try:
        if args.dry_run:
            check(not lock.exists())
            payload, digest = validate(args, state)
            print(payload, digest)
            return 0
        lock.mkdir()
        try:
            payload, digest = validate(args, state)
            check(args.approved_once == digest)
            # Never reopen the operator's mutable queue after approval.
            with tempfile.TemporaryDirectory() as folder:
                snapshot = Path(folder) / "one.json"
                snapshot.write_text(payload, encoding="utf-8")
                args.queue = str(snapshot)
                code = controller.run(args, state.resolve())
                if code:
                    return code
                fp = controller.fingerprint(json.loads(payload)["items"][0])
                check(read(state).get("receipts", {}).get(fp))
                return 0
        finally:
            lock.rmdir()
    except (ValueError, OSError, KeyError, TypeError, RecursionError):
        print("HOLD: confirm input, approval, lock and receipt before any action", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
