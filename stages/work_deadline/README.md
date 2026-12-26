# Optional stage: separate delivery and work deadlines

This is an additive, synthetic-only stage for the public reference distribution. The original 13 source files plus STAGING_SHA256.json (14 total) are unchanged. The old `engine/direct_core.py` deliberately permits delivery/lease durations 1–30 seconds and caps claim lease at that original delivery expiry. The reported 32-second real-agent success used a separate nonpublic integrated pilot with split deadlines, not this older public engine. Do not infer that the old public version can reproduce it, or that this new fixture is a real-agent measurement.

## Explicit opt-in

`work_deadline.py` imports the existing public engine and LocalPort. It accepts only fresh synthetic fixture paths named `fixture-b-host-deadline-*` with `b-host.sqlite3`. Use a new fixture; do not point it at an existing/prod store. Old reference remains the default. No A files, real identities, credential discovery, external network, platform wake, service installation or production integration. Synthetic caller creates distinct owner/worker/approval-app capabilities through already-public fixture interface. Actual authentication, trusted clock and authorization must be provided by a real host separately; this stage does not implement a production or platform signer.

Owner sends a finite delivery TTL 1..30 plus optional absolute `work_deadline` in trusted host-clock seconds, from `now+ttl` through `now+90`. Without the field, legacy 30s semantics remain. Guarded send also requires public approval gate, exact scope/request ID, approval receipt and work cutoff within that approval window. Worker can claim only before delivery expiry, with committed exact receipt/SAVED and eligible FIFO/head/seat; lease 1..90 only for explicit work grant, capped at its immutable work_deadline. Reply only within that claimed lease, exact attempt and scope, saved once. No lease renewal, automatic retry or re-registration, no old pending replay. Old receipt and event semantics are preserved; this synthetic port's receipts are not platform attestation. STOP, stale epoch, host restart uncertainty, UNKNOWN delivery and unauthorized operation are refused by existing LocalPort rules. Long work window does not extend an unclaimed delivery or relax STOP. Host must cap a real work deadline by its own verified authority.

## Reproduce on Python 3.12+ with stdlib SQLite

From the reference repository root, run:

```
python -B reproduce.py
python -B -m unittest discover -s stages/work_deadline -p test_work_deadline.py -v
```

No external dependencies or real actor required. Old suite 26/26 and normal/fault dry results 4/4, 2/4, 2/4 (fault outcomes expected), base source13+manifest verified. New 12/12. Deterministic fixture sets sent=1000, delivered expires=1030, claims at 1004, explicit work deadline 1060 and lease50, saves at 1032. This proves a 32-second logical-clock completion is accepted with the new contract; it is not 32 seconds of real model execution, latency, or a performance claim. Before claim at 1030 is refused; post-work expiry and STOP likewise; guard window overrun, changed budget/duplicate, unknown receipt, wrong capabilities, restart unresolved and nonstage path are tested.

The stage is a source candidate for review, not a release or live deployment. No publishing or production operations have been performed by this candidate.