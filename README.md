# Dots Direct B — independent reference

Unofficial personal-development reference; not an OpenAI product or endorsed by a platform. Evaluation source, not a production authentication or agent-launcher implementation. No public redistribution licence has been specified.

## What is included
- `engine/`: local queue, ID-only readiness events, receipts, reply and history persistence, bounded state and approval metadata, duplicate prevention and restart/stop handling.
- `harness/`: finite synthetic goal test (normal workflow and branch failure isolation). Its deterministic actors and goal driver are test tools, not the production agent launcher or a universal orchestrator.
- `tests/` and `STAGING_SHA256.json`: core acceptance tests and source integrity checks.

Optional activity measurement, utilization tuning and visualization are independent add-ons, not included or required by this release. The communication engine does not depend on them.

## Reproduce
Use Python 3.12+ with standard-library SQLite and a writable temporary directory. From the repository root run:

```sh
python -B reproduce.py
```

No additional pip packages, Linux machine or separate app are required. The local runner verifies source hashes and executes 26 core tests, a normal four-stage synthetic workflow, and two intentional branch-failure tests (2/4 completed with the dependent final step held). It does not connect to an actual platform or use production data. All examples use disposable synthetic fixtures. Do not use real credentials, existing databases or bypass platform permissions.

## Scope
Bounded isolated actual-agent observations are separate from these reproducible synthetic tests. This reference does not prove cold wake, fixed-person identity, full production integration, long-running operation, physical termination or actual token/quota reduction.

## 日本語
この公開版は通信・受領・応答・履歴・承認・再起動／停止の独立参照エンジンに限定します。利用量計測・効率評価・可視化は別部品で、本体の必須条件ではありません。再現試験と実AIの本番接続は別です。
