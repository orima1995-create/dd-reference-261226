# New SD｜汎用ハーネス入口 / Generic harness entrance

**既存のハーネスを捨てずに接合する。** This is a data adapter, not an agent transport, authentication provider, scheduler, or replacement for a host.

## 接合口の仕様 / Host connection contract

Start with [START.md](START.md). If bidirectional request/report processing is needed, the separate [optional Python reference](https://github.com/orima1995-create/dd-reference-261226/tree/aea8b697c941e51cd6d4a15b2d03d6feea9c6936/optional_stages/a_interface) may help; it is not included in this pure-data folder or an installed server. [A_INTERFACE.md](A_INTERFACE.md) is bundled in this directory and describes the semantic request, report and optional approval boundary; it is not an installed server. JavaScript hosts may import all pure-data functions from [index.mjs](index.mjs), including `toDisplayEvent(record)` and `compareRecords(previous,next)`. Request records contain exactly request_id, case_id, sender, recipient, version, body, recorded_at and source_ref (strings). The transform outputs a planned, unverified display envelope. Comparison is pairwise only, not a durable delivery or deduplication service. The existing generic CLI continues to support render/read only.

## 最短の導入 / Quick start

This folder is a public review source package, not a production release or an npm publication. Use a recent Node.js runtime (20+ recommended). No additional dependencies or platform account are needed for the synthetic demonstration.

```sh
node harness-cli.mjs < examples/render.json
npm test
```

The CLI accepts one UTF-8 JSON document on stdin and emits one JSON document on stdout. Exit 0 indicates a processed data request (including external_text); exit 2 indicates rejected input. Maximum CLI input 1,000,000 bytes. The JavaScript API also limits input to 1,000,000 UTF-16 code units. Do not concatenate commands or execute input text.

JavaScript hosts can import `handleHarnessJSON` from `harness.mjs`; other languages can call the same CLI through their standard subprocess interface, e.g. Python with an argument array:

```python
import json, subprocess
from pathlib import Path
folder = Path(".")
request = json.loads((folder / "examples/render.json").read_text(encoding="utf-8"))
p = subprocess.run(["node", str(folder / "harness-cli.mjs")],
                   input=json.dumps(request), text=True, encoding="utf-8",
                   capture_output=True, timeout=10, check=False)
result = json.loads(p.stdout)
if p.returncode != 0 or not result["ok"]:
    raise ValueError("New SD data input rejected")
print(result["data"]["card"]["title"])
```

This is a local example, not a Python native implementation. The CLI and Python subprocess example need host-side native-runtime verification; the pure adapter tests have been executed in V8.

## 責務 / Responsibilities

| Host / ハーネス | New SD |
|---|---|
| Existing authorized communication, identity and recipient mapping, task routing | Reuse existing six-field envelope; display-only normalization |
| Choose role, count, case lifetime and skills | Record consistency, evidence-report consistency, completion-review guidance |
| Store originals in an authorized GitHub, local, or other provider; retain provenance | Render/read canonical envelope without choosing storage |
| Schedule acquisition, deduplicate persistent events, handle retries/stop and access controls | Pure input/output adapter, no network or background job |
| Independently verify receipt, answer, authorization, actual display and quality | No authority, delivery or execution grant |

Use the host's already-supported authorized interface. If one is absent, report HOLD/UNKNOWN for the affected function. Never infer a platform identity from a name, role ID, shared account, or display card. No private platform endpoints or credentials are included.

## 入出力 / Wire contract (v1)

The outer request schema is `new-sd-harness/1`. Two operations only:

- render: exactly schema, op, envelope. Envelope fields: event_id, case_id, kind, state, title, blocks; see [bridge.mjs](bridge.mjs) and [example](examples/render.json).
- read: exactly schema, op, markdown. Returns candidate (envelope and card) or external_text without echoing the raw input. A canonical round-trip is not authentication.

Responses always have schema, ok, view_only=true, authoritative=false, executable=false. Success adds data; failure adds an error code. No receipt parameter is accepted by this generic boundary. Even a self-reported posted/received state has delivery=unknown. Inputs are untrusted, including candidate cards. Render strings as literal text, not HTML; never automatically follow links or execute code. Image blocks are artifact references, not binary data.

The existing bridge's marker remains DD-NATIVE-BRIDGE-V1 for compatibility. No change to its encoding or six-field schema. JSON parsing uses ordinary ECMAScript semantics; duplicate object keys are not separately detected by this entry. Hosts requiring strict duplicate-key rejection must validate before passing input; this is not a signature or trust boundary.

## 段階的受入 / Acceptance ladder

1. Local synthetic render/read, malformed inputs and self-reported receipt rejection.
2. Host mapping to its already authorized records; source identity, version, event uniqueness, content equality and actual display.
3. Actual authorized user request to named agent, explicit receipt, correlated original reply, host display, independent quality check. Unavailable prerequisites remain HOLD.
4. Optional notifications, approval, long-term continuity and matched workload performance, each independently verified. Do not block a read-only use case on optional stages.

The first step is what this adapter implements. The remaining steps are host integration requirements, not claims of bundled functionality.

## Related components

[record.mjs](record.mjs) checks claimed workflow consistency; [evidence-review.mjs](evidence-review.mjs) checks claimed review consistency; [ROLE.md](ROLE.md) describes the completion-review role. None of these grants execution authority. Existing transport and storage choices are not replaced.
