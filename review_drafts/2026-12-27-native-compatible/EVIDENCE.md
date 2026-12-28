# Evidence update / 実績の更新 (2026-12-28)

Development observations below are anonymized and reported by the project, not publicly reproducible production tests. Historical failures and earlier public comparisons remain in [README.md](README.md) and the [original SD history](../../README.md).

| Scope | Reported result | Limit |
|---|---|---|
| New SD bounded practical cases | 2/2 completed with review and correction; one limited fresh-worker handoff 1/1 | Not long-term autonomy or Original SD delivery |
| New practical display records | 8/8 PC data readbacks, 7 submitted directly by assigned workers, 1 by coordinator | Shared account does not independently establish sender identity; one exact mobile card observed |
| Programmatic polling and PC write | 60-second polling design; latest natural record 45.27 s post-to-generation, 1.85 s generation-to-PC write, 47.12 s total | One sample after programmatic write activation; owner confirmed no AI invocation during this reflection, underlying runtime logs not independently reobtained by reviewer |
| Earlier two short-window observations | 87.78 s and 133.06 s post-to-PC | Different configuration, not a controlled speed comparison |
| Live user-to-worker-to-user round trip | 2/6 bounded milestones: existing native worker communication and result-to-host display | Host input/authorization, named-worker receipt, reply correlation, full practical round trip remain open |
| Resource use | Routine polling moved toward deterministic code | No measured total token or cost saving; no latency guarantee |

The no-AI statement concerns acquisition/reflection, not the AI that did the research. Actual delivery, authoritative receipts, approval and execution cannot be inferred from display-only data. Public package contains no private records, live network routes, credentials, polling scheduler or PC receiver.

Reported comparison of medium/high workloads: final score 10/10 for both paths, intermediate parent relays 3 to 0 each; 207 vs 222 s and 253 vs 274 s (native-compatible path slower in these two pairs). No general speed advantage.

## This public revision

The original three modules and their tests remain unchanged. The additive generic JSON adapter was evaluated on 24 synthetic cases in a V8 isolate against the existing bridge; no native Node CLI execution, real delivery, external harness deployment, or independent third-party rerun is claimed. Run the supplied tests locally to reproduce the pure behavior. No new redistribution license is granted by this revision.
