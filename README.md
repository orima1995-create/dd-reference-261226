# Dots Direct B — independent reference

Unofficial personal-development reference; not an OpenAI product or endorsed by a platform. Evaluation source, not a production authentication or agent-launcher implementation. No public redistribution licence has been specified.

## Why this exists: ChatGPT Dots subagents

Dots Direct is an unofficial, independent project motivated by a specific practical limitation of ChatGPT Dots: a person or a collaborating Dots subagent should be able to send a work request to a designated subagent and obtain its recorded response without requiring the parent Dot to relay every message, and the team should be able to continue toward the original goal rather than stop after an intermediate step. Retaining logical seats and history across work, handling an unavailable individual explicitly, and reducing unnecessary wake/intermediary work are part of that goal.

B is the reusable communication component of that effort, intentionally decoupled from the AI Company interface/orchestrator. It provides durable request/receipt/state semantics; a host or external harness supplies the actual authorized agent connection, dispatch and dependency policy. This reference alone does **not** install a Dots adapter, start sleeping agents, guarantee permanent native identity, or remove platform limits. Those integration questions are distinct from the core tests. No paid API is needed to run the local reproduction; this is not a promise about any subscription or quota.

日本語：ChatGPT Dotsのサブエージェントへ人間から直接指示し、担当者同士も親Dotに逐一取り次がせず連携して、途中の工程で止まらず最終目的まで進む仕組みを作るのが出発点です。既存担当・論理席・履歴を保全し、障害時も確認済みの独立工程を継続することを目指します。Bはそのための通信部品で、画面・配員・工程判断とは独立させています。公開版単体で実Dotsへの本番統合・完全休眠からの直接起床・永続本人性が実現しているわけではありません。

## Three communication routes (plain language)

| Route | What happens | What it proves |
| --- | --- | --- |
| Parent relay / 親経由 | Worker A → parent Dot → Worker B | The parent carries the message. |
| Native direct / Dots標準の担当間直接連絡 | Worker A → Worker B, using the available in-session collaboration mechanism | In observed active-agent tests, the parent need not relay the result; this is **not** the B engine. |
| Dots Direct B / 独自エンジン経由 | Worker A → B's durable request/state/receipt store → Worker B via an authorized host adapter | The engine can track whether work was issued, claimed and replied to, and retain what happened. Real adapter integration is tested separately. |

**Why build B if native direct communication exists?** Direct communication is useful when the participants are available, but a work ledger that survives process changes, handles missing/ambiguous results, limits authority and preserves a trace is a separate requirement. B aims to provide that missing component, not replace all native communication. Performance of one route is not evidence for another. An orchestrator still supplies task dependencies, final-goal acceptance and the handling of unavailable workers.

日本語：①親経由は統括が逐一取り次ぐ、②Dots標準の担当間直接連絡は起きている担当同士が直接話す、③B経由は私たちが作った通信エンジンに仕事・受領・応答を記録しながら渡す。②の実測結果を③の効果と数えない。B単体は配員・案件完了を自動決定する仕組みではない。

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
