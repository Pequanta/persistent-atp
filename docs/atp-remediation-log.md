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

### Feature branches

| Checkout | Fix branch and commit | Feature branch including those fixes |
|---|---|---|
| persistent-atp | `fix/atp-evidence-and-research` · `bfcfedb` | `feat/atp-progress-and-research` · contains this log and the receiver changes below |
| Mathematics-ai-atp | `fix/atp-settlement-and-traces` · `0180593` | `feat/atp-local-search-controls` · `488e91a` and `979bec6` |

These are local branches. Each feature branch descends from the corresponding fix branch. Use both feature branches to reproduce the combined changes. The baseline assessment remains a record of the original commits. The results below supersede its defect demonstrations for these branches.

#### E1 and F1 · Retained search evidence and checkpoints

- [Admission](../src/mathproof/formal_v2_admission.py) and [reconciliation](../src/omegaclaw/formal_runtime.py) retrieve the provider's environment and MCTS progress references outside the commit lock. [Nested evidence validation](../src/mathproof/progress_evidence.py) checks hashes, environment, attempt, proof, declaration, input, root and certificate references. The limit is 128 pages and 64 MiB of nested bytes. The run records the addresses so [offline checking](../src/omegaclaw/export.py) can verify the retained records and ordered page assembly. Older exports without this manifest retain their existing coverage.
- [Observation extraction](../src/mathproof/search_observations.py) exposes bounded MCTS command and diagnostic excerpts with the omitted count. An environment-only summary marks tactic observations unavailable. These data cannot verify a proof. [Page controls](../src/mathproof/tests/test_progress_evidence.py) cover missing, reordered, changed, oversized, wrong-environment and wrong-attempt evidence. The [receiver integration test](../src/omegaclaw/tests/test_formal_v2_receiver.py) reconstructs a real service export over a scripted backend and rejects deletion of the environment artifact. Paged progress was tested with constructed records.
- The checkpoint follows reported unresolved state occurrences instead of the initial display placeholder. Its artifact records run, attempt, root, result, environment, budget and nested addresses. The flag `frontier_resume=false` is deliberate. A provider that publishes only an open root still gives the receiver only that root as a search state. Restoring an executable native frontier remains open.

#### R1 and M1 · Candidate selection and local proof search

- The [v2 fallback](../src/omegaclaw/candidate_fallback.py) runs a [bounded screen](../src/omegaclaw/candidate_screen.py) after formalization and before candidate search. It can skip a literal repeat under equal allowances, matching environment pins and no reuse artifact. It can also find a counterexample by enumerating 16 binary operations on two elements for a restricted class of identities. Unsupported syntax proceeds to ordinary search. Only scheduling changes. The screen has no authority to prove, refute or merge states. [Offline reconstruction](../src/omegaclaw/fallback_evidence.py) recomputes a recorded decision and witness from the declarations.
- The two [workflow controls](../src/omegaclaw/tests/test_bounded_fallback_workflow.py) started zero candidate searches, charged the original one parent step and rejected a changed decision digest in a separately reconstructed export. Intake and review still cost work.
- [Historical replay](implementation-assessment-2026-12-13/research_checks.py) checked all 10 searched candidates (3,807 steps). The screen would flag the P01 candidate (384 steps). XOR satisfies the premise and falsifies the conclusion at `(1, 0)`. P08 and P09 have the same recorded goals as their parents after excluding session names, and matching search settings. Their 768 steps are detectable after execution. [Lean controls](implementation-assessment-2026-12-13/ReviewControls.lean) independently check the equalities. The live text check misses both. No savings have been measured on a new batch.
- Provider `488e91a` adds opt-in `benchmark --local-rewrites` to the tactic student. It instantiates one- or two-argument local equations using terms from the target and offers at most eight proposals. Commit `979bec6` interleaves both lists, removes duplicate commands and shares the configured expansion width. The original trial limit remains in force. Evaluation now counts accepted actions beyond binder introduction. This metric alone does not measure useful progress.
- The [native P01 control](implementation-assessment-2026-12-13/native_control.py) used the archived target and a base policy offering only `intros`. With a 12-trial limit it solved P01 in five trials including three unsuccessful commands. Fresh Lean verification passed with no axioms. The control did not supply a proof or load a trained model. P01 has been inspected repeatedly and is a development control.
- The student imports the candidate type under both checked-out and tracked layouts. A tracked-files import check passed. Existing untracked corpora, package data and model files were left untouched. A clean installed wheel with its default CLI inputs still needs qualification.

#### R2 · Delivery and proof use

[Outcome reporting](../src/omegaclaw/evidence_report.py) checks the parent request, declaration and source for a supplied lemma even when the parent search fails. The [extended P02 check](implementation-assessment-2026-12-13/research_checks.py) now reports `reuse_supplied=true`, `demonstrated_reuse=false` and `stopped_stage=native-search`. Verified use still requires the separate use audit. No new reuse backend or multi-lemma capability was enabled.

### Next implementation and release checks

| Priority | Remaining change | Acceptance test |
|---|---|---|
| P0 · G1–G3 | Require full review evidence for production imports, separate planned and compiler-observed dependencies, preserve universe binders and dependency versions. Have invalidation propose coordinated downgrades through the gate. | Change a shared lemma, replay from the journal and verify that both dependent branches are blocked while an unrelated proof remains usable. Verify that score changes and similar goals confer no authority. |
| P1 · S1, S2, E1, E2 | Add a negotiated shared-assignment record on both sides, include replay references and all sibling slots, preserve partial diagnostics through interrupted settlement. Stream bounded downloads from storage. | Replay a genuine shared discharge. Interrupt settlement, reconnect, verify a single charge and recover the full paged export after the provider exits. Exercise concurrent and interrupted downloads. |
| P1 · R1 | Request elaboration under the pinned environment before candidate dispatch. Compare the full target, local context, premises and policy. Keep a receipt and charge elaboration. Require a proposed parent use and the remaining obligations. | Skip P08/P09 before their first trial. Allow a retry with a changed premise or budget. Compare old and new policies on the same elaborated targets and total cost. |
| P2 · F1 | Persist native search queue, prefix, alternatives, ordered sibling occurrences and reservations. Re-elaborate in a new session under fenced ownership. Account separately for reconstruction. | Kill the provider mid-branch and restart both services. Resume from the same frontier with no missing siblings or duplicate charges. Reject changed context, environment or page bytes. Compare against a fresh search. |
| P2 · R2 | Route two rounds from different failed obligations, track the critic and selected strategy, and permit multiple audited lemmas. Extend beyond the current same-proof scope only with durable dependency checks. | Replay a parent with two necessary lemmas. Withdraw each independently and retest through restart. Qualify MCTS reuse separately. |
| P3 · M1, T1 | Pin images, source patches, corpus, model, search profile and seeds. Exercise the installed CLI and optional MORK, PLN and critic paths on known controls. | Verify model and rule invocation counts, compare direct, research and student variants under equal total budgets on an untouched set. Publish per-problem proofs, retry and replay costs, sample coverage and unresolved obligations. |

### Reproduction on the paired branches

Use the [baseline suite commands](implementation-assessment-2026-12-13/README.md#reproduction) for the original probes and regression suites. The fixed provider should settle the controlled stagnation and accept an immediate retry. These additional controls run from the receiver root. They depend on the retained December exports. The HTTP control uses loopback and the native control needs the local Lean, Mathlib and Pantograph installations.

```bash
review="$PWD/docs/implementation-assessment-2026-12-13"
export PYTHONDONTWRITEBYTECODE=1 PYTHON_DOTENV_DISABLED=1
export PERSISTENT_ATP_FORMAL_SOURCE="$(realpath ../Mathematics-ai-atp)"
export TIKTOKEN_CACHE_DIR="$PWD/tmp/dockerization/installed-release-final/tokenizer"
PYTHONPATH=src:packages/persistent-atp-client/src .venv/bin/python -B "$review/download_checks.py"
PYTHONPATH=src:packages/persistent-atp-client/src .venv/bin/python -B "$review/research_checks.py"
(cd ../Mathematics-ai-atp && PYTHONPATH=. .venv/bin/python -Bu "$review/native_control.py")
```

### Regression results

Counts are per invocation. Several suites overlap. Skipped tests are unverified. I did not run a paid model benchmark, rebuild the deployment or kill a live provider. The final provider probe stalled during Python executor shutdown inside the sandbox. With local sockets enabled it finished successfully, including immediate retry, stagnation settlement and rejection of unsupported shared discharge.

| Scope | Observed result |
|---|---|
| Receiver fixes, full configured suite | 2,445 passed, 131 skipped, 152 subtests passed |
| Receiver feature, full configured suite | 2,462 passed, 131 skipped, 152 subtests passed. One Starlette deprecation warning |
| Provider fixes, selected formal, efficiency, student and progress suites | 159 passed, 15 skipped |
| Provider feature, student tests after expansion width change | 25 passed |
| Native MORK with local FFI | 117 passed, 57 subtests passed |
| Receiver feature, evidence subset | 161 passed, 3 skipped |
| Receiver feature, two screening cases rerun against offline exports | 2 passed |

## Phase 1–4 implementation follow-up

The branches below build on the preceding phase in each checkout. The entries supersede the corresponding open items above only within the tested scope.

### Phase 1 · `feat/atp-phase1-integrity` in both repositories

- The frozen Lean verifier now inspects the compiled theorem value and type, preserving direct constant names, actual universe parameters, header and replay source digest. The gate validates this optional receipt against the source and certificate. The [report](../src/omegaclaw/evidence_report.py) presents compiler metadata separately from the supplied lemma and rejects conflicting use evidence. Historical receipts can still lack metadata. This does not claim the full transitive dependency closure of Mathlib.
- The production receiver requires a complete managed review for verified claims. The compatibility path for incomplete legacy claims remains available to reference fixtures. Refinement dependency edges pin the supplied certificate, replay and source version.
- The trusted coordinator can call [withdraw_dependency](../src/omegaclaw/service.py) with the expected revision. It constructs a [single fenced proposal](../src/commit_gate/dependencies.py) marking the prerequisite stale and all its verified users tainted. It does not revoke unrelated leases. Reuse and status rely on the resulting claim state. Cross-proof propagation and automatic detection of external changes are outside this operation.
- The native compiler test passed with a polymorphic theorem and excluded an unused lemma. Receiver gate, report and refinement tests passed 467 with 15 skips. A final focused gate suite passed 13. The real workflow withdrawal control passed again after switching to a move-scoped lease. It checked one revision advance and rebuilt both statuses from the export.

### Phase 2 · `feat/atp-phase2-evidence` in both repositories

- Provider `POST /formal-elaborate` admits a candidate signature against a matching settled parent and checks its environment again before returning the structured target, ordered locals, source, request digests and elapsed time. No search or certificate is created. The [bounded workflow](../src/omegaclaw/elaboration_screen.py) requests this only for equal allowances without added lemmas. It verifies the receipt and compares the expression, universes, ordered context, imports and prefix. The original parent request fixes the search deployment. A provider without preflight support falls back to search. The task deadline covers this work. It does not consume a tactic step. The comparison is conservative and does not implement arbitrary kernel definitional equality.
- A scripted backend over the real HTTP route and receiver dispatcher skipped `(True)` after `True`, with zero candidate searches. Offline reconstruction detected a changed context. The historical control found exactly P08 and P09 using the new admission comparison and independently checked the archived native roots. No new benchmark savings are claimed.
- Reference storage reads file ranges and PostgreSQL reads bounded bytea slices. The receiver checks authorization before each read, hashes the manifest incrementally and leaves the ordinary client's part and full hash verification in place. HTTP tests passed 30 including a 20 MiB read with whole-object access forbidden. PostgreSQL range queries still need a live database run.
- Shared discharge diagnostics now carry the original producer and slot, Lean inspection, holes and replay boundary. The receiver checks them against the ordered replay steps and preserves a missing command as such. The provider lifecycle tests passed 17 and native observation tests passed 10. These tests cover trace conversion and receipt consistency. A shared assignment still cannot be a published v2 tactic edge. A negotiated certificate protocol and live shared-assignment replay remain open.

### Phase 3 · `feat/atp-phase3-frontier` in both repositories

- The frozen source backend supports opt-in recovery with `MATHS_AI_FROZEN_RECOVERY=1`. An interrupted running attempt is eligible on provider startup only when its original open reservation, persisted admitted input, credentials of the deployment (model, environment and profile), time allowance and local frontier still match. An explicit retry from a settled attempt continues to use the v2 initial-input contract. The public v2 capability is unchanged.
- The local frontiers use an exclusive process lock, a digest, atomic replacement and fsync. Search retains the priority queue, tie order, alternatives, command prefixes, trial history, ordered sibling contexts, expansion state and original deadline. Every accepted prefix is reconstructed in a new session before queue continuation. The receiver checks reconstruction, search and internal verification charges separately. An uncertain pending tactic remains charged and settlement conservatively consumes the reservation. A checkpoint awaiting verification requires reconciliation. It cannot promote a claim.
- The [native control](implementation-assessment-2026-12-13/frontier_control.py) and the [provider process control](implementation-assessment-2026-12-13/provider_restart_control.py) hard-exit a temporary process with two live siblings. A new process restored one prefix step and finished both children. The provider reopened its own SQLite run, retained one attempt, charged three search steps, one reconstruction and three internal verification steps. A separate independent replay verified the certificate. The controls use a deterministic policy and real Lean. The provider control uses in-process worker transport. Three additional provisioned tests passed with the actual frozen model including source replay and rejection of invalid proofs. They did not kill the trained worker.
- Local checkpoint and observation tests passed 36. Provider ownership, compiler and lifecycle tests passed 19. Multi-host takeover, MCTS tree restoration and simultaneous failure of the receiver and deployed provider are unqualified. Keep recovery opt-in.
- Reproduce from the receiver root using the environment above and `(cd ../Mathematics-ai-atp && PYTHONPATH=. .venv/bin/python -B "$review/provider_restart_control.py")`. The control manages its own temporary state and flag.
