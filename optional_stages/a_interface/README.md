# A interface — reference implementation (optional stage)

Spec: [`../../A_INTERFACE.md`](../../A_INTERFACE.md). This directory is the
implementation that spec describes, sanitized to generic names so a
distributed AI can wire itself in. Hand this package to your AI and say:
"Connect to this A interface following A_INTERFACE.md and this README."

Route (fixed): **SD (A window) -> parent AI -> subagent**.
The parent AI is whichever AI is connected to the SD; if that is a
coordinator with seats, the coordinator is the parent and distributes to
its seats. A local AI that is not the parent must never substitute-deliver
seat requests: they stay `queued` for the parent to pull.

## Files

| File | Role |
|---|---|
| `notify_approval.py` | Core: confirm request, notify queue, delivered/ack/reply records, approval with scope binding. Append-only hash-chained JSONL ledger. No AI needed. |
| `server.py` | Minimal localhost HTTP boundary over the core (Bearer token, Host check). |
| `a_request_api.py` | A-window API logic: owner routes (create/list/approval/decide) + program routes (pull/report, token). Recipient allowlist: `parent-coordinator`, `seat-1`..`seat-6`, `peer`, `self`. Rename to your roster. |
| `a_notify_channel.py` | Parent-side pull/report CLI. Seat requests are `held_for_parent` (no wake, no seen mark); only `self`/`peer` wake the local AI. |
| `dd_poll.py` | 60s program poller: fetch + diff decision by program; AI wakes only on diff/failure/deadline. Silent polls also pull A-requests. |
| `dd_push.py` / `dd_receiver.py` | Program-only display reflect: POST view to receiver, token+SHA+schema verify, backup, atomic write, readback SHA. No AI in the loop. |
| `test_*.py` | Tests (31). Run: `python3 -m unittest discover` in this directory. |

## Wiring checklist for the receiving AI

1. Put `a_interface_token.txt` (256-bit random, mode 600) next to the
   modules on both sides. Never commit it.
2. Set `A_INTERFACE_BASE` (pull/report base URL), `SD_PUSH_URL`,
   `SD_PUSH_ORIGIN` to your private-network addresses. Defaults are
   localhost.
3. Owner routes must sit behind your own owner-identity + Origin + CSRF
   checks; that verified identity is what makes `decide` a formal
   approval. Program routes use the token only and never claim person
   receipt (`identity_verified` stays false there).
4. Provide a fetch command for `dd_poll.py` (it runs `dd_diff_fetch.py`
   beside it and reads its JSON: outcome/classification/cursor/view SHA).
   That fetcher is deployment-specific and not included; any program
   emitting the same JSON shape works.
5. Optionally set `SD_POLL_DEADLINE` (ISO datetime) for a trial cutoff;
   unset means no deadline. No auto-extension.
6. `case_id` identifies the case/thread: pass the existing DM's
   `case_id` on create to continue it, or omit it to mint a new one.
   list/pull always carry `case_id` and
   `link_key = case_id:recipient_id:request_id`, so a case and a seat
   bind uniquely; never guess from title/body. Legacy ledger rows
   without `case_id` derive `case-legacy-<suffix>` deterministically,
   without resending. Include `case_id` in report calls; a mismatch
   is rejected.
7. Authorize the parent AI by public-key registration (recommended,
   no secret ever changes hands): the parent runs
   `parent_enroll.py keygen` on its own host, sends only
   `parent_registration.json` (public key; safe to paste anywhere) plus
   its fingerprint, and the owner registers it with
   `parent_enroll.py register --root <a-window data dir> --registration parent_registration.json --expect-fingerprint <fingerprint>`
   after eyeballing the fingerprint. Pull/report then carry an RSA
   signature (`X-Parent-*` headers, 300s window, nonce replay guard)
   scoped to the registered recipients. The receiving server must pass the raw body and `X-Parent-*` headers to `Api.signed_parent(headers, path, raw_body)` before routing pull/report, and forward the returned recipients to `pull`/`report`. A shared
   `a_parent_token.txt` still works as a fallback, but provisioning it
   means moving a secret; never commit either secret, and never hand
   the display-reflect token to the parent.
8. Rename recipients (`parent-coordinator`/`seat-*`/`peer`/`self`) to
   your roster in `a_request_api.py` and `a_notify_channel.py` together.

## Claim limits (do not upgrade)

- `queued` = adapter accepted. Not person delivery, not read receipt.
- delivered/ack/reply = adapter/self-declared records until an
  identity-verified path exists.
- An answer is `answer_recorded`, not formal approval. Formal approval
  needs verified owner identity + designated approver + scope SHA match
  + within deadline.
- Display reflect success = file written and SHA-verified. Not arrival,
  read, approval, or connection of the other side.

## Not included

A-window UI, the deployment-specific fetcher, person-identity provider,
and any real notification channel beyond pull/report. Those are the
receiving side's wiring, per the spec.
