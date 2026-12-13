# ATP remediation plan and implementation log

13 December 2026 · [Assessment and reproductions](implementation-assessment-2026-12-13/README.md)

The receiver starts at `2e6d5b2` on `fix/atp-evidence-and-research`. The provider starts at `5d1d8e3` on `fix/atp-settlement-and-traces` with local student work already present. Feature branches build on the respective fixes. This file records both workstreams. Tests of historical evidence and synthetic failures are distinct from a new deployed benchmark.

## Plan and evaluation criteria

| ID | Change in dependency order | What can be evaluated directly | What requires a longer experiment |
|---|---|---|---|
| G1 | Bind claim, exact review, source, environment and replay in the gate | Replay P02 through fresh gates, mutate each input separately, check rejection without a revision advance | Independent subject-matter review of informal meaning |
| G2 | Enforce child identity, leaf source, AND/OR closure, immutable occurrence identity | Five children, missing and duplicate slots, bad types, wrong source, score-only status, cycles and open siblings | Cross-backend proof corpus |
| G3 | Freeze verified dependencies and guard validity transitively | Change a dependency or demote a lemma under a verified parent | Multi-lemma compiler use receipts, cross-proof invalidation |
| S1 | Make provider settlement total and retry safe | Controlled stagnation, malformed outcome, immediate and concurrent retries | Process termination during database or filesystem failure |
| S2 | Preserve shared discharge evidence and reject incomplete traces | Convert shared and malformed traces without a fabricated tactic | End-to-end shared assignment through a versioned protocol |
| E1 | Retain nested progress and environment evidence, publish useful failed observations | Verify pages, corrupt one, check offline reconstruction | Measure context quality across full searches |
| E2 | Make large proof evidence retrievable | Retrieve P07/P08 with the ordinary client, reject corruption and oversize input | Load, byte budgets and interrupted downloads at scale |
| R1 | Filter repeated and false candidates, improve local construction | Lean controls for P01/P08/P09, repeat and invalid-input tests | Paired runs to measure actual saved work and new proofs |
| R2 | Make lemma supply and use observable separately, then iterate over explicit obligations | Controlled supplied/unused and used paths | Two research rounds and two required lemmas with withdrawal controls |
| F1 | Connect checkpoints to admitted states and durable frontier evidence | Check actual root and sibling provenance after admission and restart | Kill ATP mid-branch, reconstruct Lean state, reject drift, reconcile cost and continue |
| M1 | Qualify policy and model changes under reproducible inputs | Confirm clean imports, record revisions, compare reported costs and productivity | Paired GNN, MCTS and student tests at equal total cost on an untouched set |
| T1 | Reconcile stale receiver tests with retry policy and structured errors | Run failing cases and full suites including native MORK | Deployment qualification on pinned images |

## Implementation and evidence

### Fix branches

- **G1** · The writer verifies literal UTF-8 bytes, original target, assumptions, specification, exact relation, source, reviewer, environment, review request and received response hash. The initial and recovered job can present the same JSON keys in different orders. Both encodings are reconstructed. The separate trusted host path binds its human review, toolchain, rationale and declaration. Managed reuse checks the same evidence. Older unstructured fixtures without the managed specification remain a compatibility path. Checks ensure internal consistency and do not establish semantic truth or authenticate a model.
- **G2** · The gate checks ordered IDs and unique integer slots on the resulting graph, rejects rejected-tactic success, guards occurrence fields and checks finite closure from leaves through all required children. It checks the v2 graph against the durable provider result and requires a replayed root for state verification. See [graph integrity](../src/commit_gate/graph_integrity.py), [review binding](../src/commit_gate/review_binding.py) and [negative tests](../src/commit_gate/tests/test_resulting_graph.py).
- **G3** · Verified dependencies are immutable. Verified users cannot retain an invalid prerequisite, and cycles cannot justify promotion. A coordinated downgrade remains possible. Compiler-derived, versioned dependency closure and automatic taint propagation are still outstanding.
- **S1/S2** · Provider commit `0180593` maps quiet rounds to the v2 stagnated disposition while retaining the native outcome. Finished owner callbacks cannot remove a replacement attempt. Publication errors after quiescence settle conservatively. Unsupported shared discharge and incomplete traces keep the root open and cannot generate proof edges. The provider retains the trace as diagnostic evidence when serializable. A new protocol representation for shared assignments remains outstanding. The [provider suite](../../Mathematics-ai-atp/maths_ai/formal/tests/test_lifecycle_settlement.py) and related subsets passed 159 tests with 15 skips.
- **E2** · The ordinary client negotiates a manifest for artifacts over 16 MiB. It verifies each 4 MiB part, retries a transiently interrupted part once and checks the assembled hash and length. Requests always use the original grant. Upload and HTTP message limits are unchanged. Downloads have a 128 MiB bound. The server still reads the full artifact per request and retries do not survive client process exit. The [loopback check](implementation-assessment-2026-12-13/download_checks.py) recovered P07 (19,250,123 bytes) and P08 (20,937,691 bytes) with identical bytes and valid chain heads.
- **T1** · Intake tests now distinguish malformed responses from complete nonexact judgments. Research tests assert the stable stale-authority code and continue through lease and data checks.

The [original gate probe](implementation-assessment-2026-12-13/gate_checks.py) reproduced the unchanged P02 head and rejected all 17 negative cases. Gate, alignment and cycle subset results were 489 passed and 15 skipped. The restart, evidence and fallback subset passed 85 with 5 skips. Native MORK passed 117. Client and reuse subset passed 72. The subsets overlap. An initial full run exposed a JSON-order problem after restart and incompatibility with historical and host fixtures. Those findings led to the separate checks above.
