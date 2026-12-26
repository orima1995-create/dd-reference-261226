# Optional stage: separate delivery and work deadlines

This is an additive, synthetic-only stage for the public reference distribution. The original 13 source files plus STAGING_SHA256.json (14 total) are unchanged. The old `engine/direct_core.py` deliberately permits delivery/lease durations 1–30 seconds and caps claim lease at that original delivery expiry. The reported 32-second real-agent success used a separate nonpublic integrated pilot with split deadlines, not this older public engine. Do not infer that the old public version can reproduce it, or that this new fixture is a real-agent measurement.

## Explicit opt-in

`work_deadline.py` imports the existing public engine and LocalPort. Its path guard accepts synthetic fixture directories named `fixture-b-host-deadline-*` with `b-host.sqlite3`; it is not a general freshness or production-authentication check. For evaluation, create a new empty temporary fixture directory/store using the supplied tests. Do not point it at any existing database or real credentials. Old reference remains the default. No A files, real identities, credential discovery, external network, platform wake, service installation or production integration. Synthetic caller creates distinct owner/worker/approval-app capabilities through already-public fixture interface. Actual authentication, trusted clock and authorization must be provided by a real host separately; this stage does not implement a production or platform signer.

Owner sends a finite delivery TTL 1..30 plus optional absolute `work_deadline` in trusted host-clock seconds, from `now+ttl` through `now+90`. Without the field, legacy 30s semantics remain. Guarded send also requires public approval gate, exact scope/request ID, approval receipt and work cutoff within that approval window. Worker can claim only before delivery expiry, with committed exact receipt/SAVED and eligible FIFO/head/seat; lease 1..90 only for explicit work grant, capped at its immutable work_deadline. Reply only within that claimed lease, exact attempt and scope, saved once. No lease renewal, automatic retry or re-registration, no old pending replay. Old receipt and event semantics are preserved; this synthetic port's receipts are not platform attestation. STOP, stale epoch, host restart uncertainty, UNKNOWN delivery and unauthorized operation are refused by existing LocalPort rules. Long work window does not extend an unclaimed delivery or relax STOP. Host must cap a real work deadline by its own verified authority.

## Reproduce on Python 3.12+ with stdlib SQLite

From a fresh evaluation clone at the reference repository root, check out a fixed tested source version and verify its stage manifest before running:

```
git checkout --detach ed908003c90b7471a61cdd9bf6256f39b80708dc
python -B -c "import pathlib,json,hashlib; p=pathlib.Path('stages/work_deadline'); m=json.loads((p/'STAGE_SHA256.json').read_text(encoding='utf-8')); assert all(hashlib.sha256((p/k).read_bytes()).hexdigest().upper()==v for k,v in m.items()); print('stage integrity OK:',len(m))"
python -B reproduce.py
python -B -m unittest discover -s stages/work_deadline -p test_work_deadline.py -v
```

The original frozen evidence, code, tests and manifest remain available at that commit; a later documentation-only revision updates its accompanying stage manifest. No existing database is required or allowed for these reproduction steps.

No external dependencies or real actor required. Old suite 26/26 and normal/fault dry results 4/4, 2/4, 2/4 (fault outcomes expected), base source13+manifest verified. New 12/12. Deterministic fixture sets sent=1000, delivered expires=1030, claims at 1004, explicit work deadline 1060 and lease50, saves at 1032. This proves a 32-second logical-clock completion is accepted with the new contract; it is not 32 seconds of real model execution, latency, or a performance claim. An unclaimed request at 1030 is refused; post-work expiry and STOP likewise; guard window overrun, changed budget/duplicate, unknown receipt, wrong capabilities, restart unresolved and nonstage path are tested.

The stage was initially frozen as an unpublished source candidate; `RESULT.json` records that historical test/freeze status. It has now been published as an optional synthetic evaluation stage, not a live deployment. The actual 00:23 isolated 32-second reply and subsequent 01:13 single-request production observation used a separate private authorized integration, which is not included. No live operations were performed by this stage; full or repeated production connection remains unproved.