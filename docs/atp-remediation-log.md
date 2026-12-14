# ATP remediation plan and implementation log

The [deployment qualification specification](deployment-qualification.md) defines the phase 1–4 controls and the [v3 budget](deployment-qualification/bounded-v3.json). The [live end-to-end run](#end-to-end-execution-on-the-paired-candidate) passed a direct proof and the recovery checks after a receiver correction. Both refinement cases missed their mathematical targets. Full deployment qualification remains open.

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

### Phase 4 · `feat/atp-phase4-research` in both repositories

- [Client policy](../packages/persistent-atp-client/src/persistent_atp_client/models.py) and the contract 2.4 schema accept an explicit `RefinementPolicyV3`. The public Omega marker is `bounded-v3`. The existing policies retain their original allowances. A v3 task can make one initial parent attempt and at most two research, candidate and parent rounds. It stops on verification, a refusal, a missing new obstruction, cancellation, expiry or insufficient allowance. Each round protects the candidate and parent search and replay ceilings before requesting research. Each generation has a durable reservation and a response digest. Uncertain delivery still requires reconciliation.
- [Round selection](../src/omegaclaw/research_rounds.py) takes the first new mathematical proposal with a complete specification and two distinct consequences. The first describes the proposed parent application. The rest describe remaining obligations. A repeat from an earlier round is excluded. These are model proposals and neither their relevance nor their truth follows from their schema. The request includes prior supplied claims and up to three existing critic records, with an omitted count. This policy does not invoke an additional critic. Candidate screening reuses the finite witness and equal-budget preflight rules.
- The [obstruction compiler](../src/context_compiler/obstruction_runtime.py) once paired a later formal run with a previously retrieved obstruction from the same claim. The new control reproduced this in round two. Retrieval is now scoped to the leased obstruction, its producing run, states and attempts. The round and predecessor are checkpointed together. Completion of a previous round cannot allocate a new research slot for the same obstruction.
- [Lemma reuse](../src/omegaclaw/lemma_reuse.py) accepts exactly two distinct standalone declarations only through the second bounded refinement under the same proof, imports and pinned environment. The receiver reconstructs and rechecks the original certified binding, records both versions on dependency edges, exposes both declarations to formalization and supplies their checked source to Lean. A fresh compiler inspects the parent proof value for **every** requested constant before promotion. This proves actual use in that term. It does not prove no alternative proof exists.
- [Gate checks](../src/commit_gate/dependencies.py) independently bind the claim, source, certificate, replay, dependency versions and successful use audit. Compiler metadata, when present, must include all supplied names. A coordinator omitting the failed audit could not promote the replayed parent. [Offline reconstruction](../src/omegaclaw/round_evidence.py) checks the original dispatches, native charges, generation receipts, selected plans, obstruction lineage and actual-use evidence. The report remains separate from live model provenance.
- Provider `2a24610` checks the closed expression, ordered local names, seed fingerprint and distinct declared universe names on MCTS replay. Its receipt records `replay_scope=closed-statement` and `source_prefix_replayed=false`. The fixture backend now supplies the full statement like the search implementation. A native control admitted the parent signature and confirmed that a fresh Pantograph session could resolve an imported proof but could not resolve the source-local lemma. MCTS parent reuse stays disabled. It needs an environment that carries the checked prefix through search and replay and a parent proof-term audit.

### Reproducing the new behavior

From the receiver checkout with the environment variables above, the [round controls](../src/omegaclaw/tests/test_research_rounds.py) use controlled model and search responses, actual native Lean compilation, real receiver jobs and gated journal writes. The positive control used two generations, three parent attempts, two candidate searches, nine search steps, three replay steps and one parent use audit. A restart between rounds preserved the first generation. Withdrawing either lemma tainted the parent and left the other verified. Negative controls rejected a missing plan, an altered generation identity and an unused second lemma. An insufficient budget stopped before a second generation. These controls do not measure general proof success.

```bash
.venv/bin/python -m pytest -q src/omegaclaw/tests/test_research_rounds.py packages/persistent-atp-client/tests/test_bounded_contract.py
```

For a managed task use the existing proof or creation fields and set the following explicit limits. The numbers are an example, not a performance recommendation.

```json
{
  "refinement_policy": "bounded-v3",
  "max_cycles": 3,
  "max_research": 2,
  "timeout_seconds": 600,
  "refinement_budget": {
    "version": 3,
    "initial": {"max_steps": 48, "wall_clock_ms": 30000},
    "candidate": {"max_steps": 48, "wall_clock_ms": 30000},
    "parent": {"max_steps": 48, "wall_clock_ms": 30000},
    "replay": {"max_steps": 64, "wall_clock_ms": 15000},
    "total_search_steps": 240,
    "total_replay_steps": 320,
    "max_parent_attempts": 3,
    "max_research": 2
  }
}
```

### Native shared assignment follow-up

The [paired replay control](implementation-assessment-2026-12-13/shared_replay_control.py) used the MCTS image `a8d18f2fd427` and its companion Lean 4.10.0-rc1 executable with SHA-256 `c847127b1a75d574f3e6d86c53c431c761dea0730773a524685ee0624c10acb8`. For `∃ n : Nat, n = 0`, Lean closed the witness goal by assignment after `constructor` and `rfl`. A different session replayed the portable artifact and certified the same proof. The receiver kept child slot 1 with a complete inspection after step 2 and no invented command. It rejected a changed slot, a later boundary and an unresolved hole. Two live provider tests passed for this assignment and repeated identical sibling targets. This supersedes the earlier absence of a native replay control. Public v2 still rejects publication of a shared assignment as a tactic. A versioned protocol for that case remains open.

Set `PANTOGRAPH_TEST_REPL` to the matching companion executable in its Lake checkout and run from the receiver root. The script uses the provider interpreter for Lean and the receiver interpreter for diagnostic validation.

```bash
(cd ../Mathematics-ai-atp && export PANTOGRAPH_TEST_SOURCE_ROOT="$PWD/lean_project" && PYTHONPATH=. .venv/bin/python -B "$review/shared_replay_control.py")
```

### Paired local history

| Branch in each repository | Receiver | Provider |
|---|---|---|
| `feat/atp-phase1-integrity` | `151dbd0` | `ee0b7cf` |
| `feat/atp-phase2-evidence` | `6cd401a` | `d7688f5` |
| `feat/atp-phase3-frontier` | `681ef65` | `8ad747e` |
| `feat/atp-phase4-research` | This log and the phase 4 changes | `2a24610` |

All branches are local. The fourth branch in each checkout contains the three preceding phases. The existing local changes to the provider's flat policy, actions, retrieval assets and packaging remain outside the phase commits.

### Regression checks on the paired phase branches

All counts below are per invocation and overlap. Skipped tests remain unverified.

- The provider's phase 3 formal, student, efficiency and progress selection passed 164 with 15 skips. On phase 4 the formal suite plus both native compiler tests passed 142 with 10 skips. The latter included the dedicated source admission and closed-statement scope controls. An earlier run rejected three expression-only fixture certificates. Updating the fixture to emit the admitted seed fields resolved those failures without relaxing the replay guard.
- An initial receiver run loaded the earlier workflow with a later helper while edits were in progress. The three failing round tests passed in a fresh process. An overlapping Omega group passed 948 with 23 skips. One separate run of the bounded group observed `OBSERVATION_SUSPENDED` in a v1 managed task. Its saved state did not retain the underlying error. The complete bounded group passed 81 on rerun. Treat this as an unresolved intermittent observation failure.
- Additional v3 checks established that success on the first retry avoids generating a second response. A malformed second response settled through its own retained receipt, consumed exactly two research slots and never reopened the first generation.
- The final broad receiver run passed **2,476 tests and 152 subtests**, with 131 skipped and a Starlette deprecation warning. The configured test roots included the Omega tests in that run. The final round-only run passed all **seven** tests, including two added after broad collection. The counts overlap.
- No production rollout, paid research generation or held-out model comparison was run. The receiver controls used scripted proposals, Lean and local service fixtures. The native MCTS checks used a local executable without starting a deployed search service. The PostgreSQL range path still needs a provisioned database trial.

### Deployment qualification specification · 13 December 2026

- Added the [acceptance criteria and execution guide](deployment-qualification.md) and the [policy-only v3 input](deployment-qualification/bounded-v3.json). The example matches the managed task budget above. The manifest input check passed for its own pinned provider and patches. The effective provider in a new image still needs comparison with the paired branch.
- Reproduced the acceptance client emitting `bounded-v1` with three cycles and two research generations. Omega rejected that frame before dispatch. The deployment preflight must pass after the client is corrected.
- Two local checks of the guide's offline evidence command passed using controlled search, native Lean replay and fixture reports. It accepted a two-round export, rejected a changed count and classified a valid early success as a missed two-round path. These checks used the fixture budgets. The deployed services and live model remain untested against the proposed criteria.

### Deployment qualification implementation plan · 13 December 2026

Branch `feat/phase1-4-deployment-qualification` starts at `e4fce71`. Resolve the [entry checks](deployment-qualification.md#1-candidate-and-entry-checks) before interpreting any deployment results.

| Order | Change | Direct evaluation | Deployment evidence still needed |
|---|---|---|---|
| 1 · Q0.1 | Reconstruct the committed phase 4 provider from a pinned upstream base. Reconcile the construction, local application, nonprogress and replay changes against that tree. Pin the lockfile and effective source inventory. Exclude working-tree edits. | Apply the declared series in a clean temporary checkout. Compare the result with the reviewed provider, test hash drift, exercise the combined search and replay code. | Recompute hashes in immutable images and run native model and database checks. |
| 2 · Q0.2 | Derive the Omega marker from the validated policy. Keep legacy defaults. Reject mismatched versions and limits before dispatch. | Exercise all three policy versions through the task builder, Omega and SDK. Test invalid frames and run the documented preflight. | Repeat with the installed acceptance image and receiver. |
| 3 · Q0.3 | Keep the one-round release gate. Require a distinct v3 case with original operations, export, generation lineage and audited use of both lemmas. Bind the evidence to the submitted input and the selected installation. | Test both proof paths, altered reports, missing evidence and the release workflow with controlled services. | A predeclared live case must actually reach two rounds. Retain the model calls and independent host and CI results. |
| 4 · Verification | Update the specification and runbook with runnable commands, measured results and remaining limits. | Run the affected suites and static checks. Distinguish a missed trigger from failed verification. | Q1–Q5 still require their own evidence. No release decision follows from passing entry checks alone. |

### Deployment qualification results

13 December 2026 · `feat/phase1-4-deployment-qualification` · [Commands and decision rule](deployment-qualification.md#5-execution-guide)

| Scope | Changes and direct observations | Evidence outstanding |
|---|---|---|
| Q0.1 · Provider | [Runtime manifest v2](../deploy/runtime-manifest.json) pins `dc98ed22`. A fresh public fetch and a disposable local reconstruction both reproduced the package at `2a246104` before the construction patch. The combined inventory includes the lockfile. The Docker provider-packages stage installed the locked CPU dependencies and independently matched the final digest. The build and release assessor now share [nine native test scopes](../src/omegaclaw/config/provider-native-tests.json). | Remeasure the native-assets, provider and receiver-production images with the complete six-image installation. The intermediate provider stage alone cannot establish runtime identity. |
| Q0.2 · Policy | The builder emits the validated version, retaining v1 defaults. Installed wheels and the clean acceptance image passed the three Omega and SDK round trips. The isolated Compose reference receiver returned identical evidence after recreation. | Show actual installed v3 admission over the full WebSocket and HTTP path. Reference acceptance makes no mathematical verification claim. |
| Q0.3 and Q5 · Research | [The release driver](../scripts/release-live-acceptance.sh) adds a predeclared two-round case and Omega interruption. [The assessor](../src/omegaclaw/two_round_qualification.py) binds the original frame, case, source, policy, operations, export and use audit. CI collection repeats the assessment from the archive. Controlled Lean trials distinguished early proof, two rounds and changed evidence, including a substituted policy with an internally consistent input frame. | An authorized live run must actually reach both rounds. Verify provider responses and model provenance separately. Early proof preserves the result and leaves the second round unexercised. |
| Q3.3 · Storage | **31 tests passed** on a private PostgreSQL 18 instance. The [HTTP download tests](../src/artifacts/tests/test_postgres_download.py) used the original P07 and P08 exports, a test-only grant and bounded reads. Interrupted transfers recovered with the expected hashes and journal heads. Corruption, missing grants and oversize downloads were rejected. CI requires both cases with generated bytes when archives are absent. | Repeat through the deployed production receiver with authorized historical evidence. |
| Q4.1 · Observation | Status reconstruction now holds the shared journal lock. Omega persists the typed exception, cursor and event sequence without copying arbitrary exception text. The reference restart control passed. | Check the original task and operation after actual Omega and receiver interruptions. The lock correction addresses a concrete race. It cannot conclusively attribute the earlier suspended observation. |
| Q4.3 · Frontier | The provider patch restores reserved local applications, prior dispatches and the neural queue. The new [checkpoint assessment](../src/omegaclaw/frontier_qualification.py) checked a real interrupted process with controlled predictions and native Lean. Attempt 1 retained both siblings, resumed with `trivial` at node 1 and passed independent replay. Three trials, one reconstruction and three internal verification steps left nine of sixteen. The dedicated Compose override validated. | The trained deployment must stop at a stable split and satisfy the stopped-volume comparison. A missed trigger supplies no continuation evidence. |

The reviewed provider excludes local edits to `flat_actions.py`, `flat_policy.py`, `retrieval_artifacts.py` and `pyproject.toml`. The isolated Docker build context also excluded the untracked `frozen-expansion-schedule.patch`. Only the two manifest-selected patches are applied. The previous patch files remain historical inputs for older revisions.

The combined provider passed **87 tests with no skips** using the pinned Mathlib, Pantograph and local trained GNN assets. Both installed wheels passed the offline tokenizer, packaged resources, launcher and reference smoke checks. The receiver suite passed **2,504 tests and 152 subtests** with 133 skips and one Starlette deprecation warning. Skips supply no evidence. A separate run of the deployment manifest, research rounds and release checks passed **91 tests** including the final budget substitution check added after broad collection. Counts are per invocation and overlap.

The first broad receiver run reported a managed task `InterfaceError` after settlement and an older workflow assertion loaded before the Omega restart case was added. The latter expected one fewer stage. Both tests passed after the lock change and a fresh collection. Both managed Omega paths also passed four consecutive repetitions each. Keep the original failure evidence for comparison.

Local logs and process snapshots are retained under `.runs/deployment-qualification/20261213-entry/`. These controls did not run the full live stack, spend model budget, push a branch, dispatch remote CI or reproduce the installation on a second host. The remaining Q1–Q5 controls must be judged against their individual evidence criteria.

### End-to-end execution on the paired candidate

13 December 2026 · `feat/phase1-4-end-to-end` · run `e2e-20261213t1621z`

The test starts from a clean Git archive of `c1555af`. Its build inventory matches the previous staged source, `39067879e143329a7dcf8584950c2b9672de6a8f3150f499b6a3353c8f2bc0f0`. The execution copy substitutes the run tag for `:local` in Compose and the three launch scripts that invoke images directly. Docker build contexts point at the corresponding tagged inputs. No default image tags, existing projects or adjacent provider edits are used for the test.

The [qualification guide](deployment-qualification.md) defines the evidence. The execution plan and local records live under `.runs/deployment-qualification/e2e-20261213t1621z/`. Keep credentials and original private traces out of Git.

1. Build and inspect all six images. Run reference recreation and the PostgreSQL checks on disposable state.
2. Validate the pinned GNN bundle, native search, replay and Mathlib reuse. Require actual executions in every declared scope.
3. Start a fresh database, provider, receiver and binding. Check readiness before attaching the acceptance client and Omega.
4. Submit `implication` once with a 600-second task deadline. Require the exact target, a settled operation and an independently verified export.
5. Check one-round real cancellation, then the predeclared v3 `odd_natural_sum` case. Preserve early success as an unexercised second round.
6. Test lost replay delivery and isolated interruptions. Check original identifiers, costs and terminal evidence.
7. Run the retained Putnam cases only after the preceding checks pass. Preserve failures and avoid duplicate model calls.

#### Build and runtime checks

| Check | Observed result | Local evidence |
|---|---|---|
| Build identity | All six image inventories matched the archived candidate. Native-assets, provider and receiver-production independently matched the effective provider digest `9bd4fbabaad2d5815be362216ceaf134f41356b3cf02f953d84fa2e6bac93447`. | `image-sources.json`, `source.json`, `build/`, `isolation.diff` |
| Reference and storage | The recreated reference receiver returned identical evidence. All 31 PostgreSQL 18 tests passed with both historical downloads. The live project used the separately pinned PostgreSQL image. | `reference/`, `storage.json`, `storage.log`, `postgres-image-pin.txt` |
| Native build | Cargo build and test passed. The native library passed 79 MORK tests and 18 gate projection tests. The provider verified the model revision `8aba6262` from a local seed. | `mork-build.json`, `mork-coverage.json`, `model-seed.log` |
| Native execution | The initial root-run gate failed and was stopped after a targeted reproduction. All four guard cases then passed under the service account. The corrected full gate passed **87 native tests** in 598 seconds. All **five Mathlib reuse checks** passed in 359 seconds. Neither suite skipped a test. | `guard-diagnosis.log`, `guard-default-user.log`, `checked/native/native-provider-coverage.json`, `controlled-reuse/controlled-reuse-coverage.json` |
| Deployment | The isolated production receiver, PostgreSQL and formal provider became healthy. Initialization, schema and binding exited successfully. An uncached readiness probe returned HTTP 503 with `pending`. The standard bounded probe confirmed both storage and formal readiness after refresh. | `implication/services.json`, `implication/ready.json`, `implication/boot.log` |

**Launcher correction** · The native release script ran the test process as root against read-only checkouts owned by UID 10001. Git rejected their ownership. Lake interpreted the missing dependency origin as a change and attempted to replace packages. [The launcher](../scripts/release-native-acceptance.sh) now grants the provider user a newly created report file and runs the tests with the image's default identity. This keeps Git ownership checks and read-only volumes intact. The [workflow regression](../src/omegaclaw/tests/test_release_workflow.py) checks the invocation and parses each shell entrypoint separately. All 67 release workflow and assessment tests passed. The host-side fix is `64e6f10`. The application images tested here remain `c1555af`. Release qualification of a later checkout requires new matching image inventories.

#### Live results

The runs use DeepSeek `deepseek-flash` and the `constructed-best-first-v1` provider with `Init,Mathlib`. Each independent case has its own Compose project, journal and artifact database. Only the verified model volume is shared.

| Case | Result | Evidence |
|---|---|---|
| Implication | **Pass.** Omega delivered the exact theorem. The parent verified on its first attempt with four of 48 steps, zero research generations and one independently verified replay. The recovered export and final receiver report agreed at revision 10. | `implication/offline-check.json`, `implication/provider-after-case.json` |
| One-round real cancellation | **Failed verification.** The parent and candidate each exhausted 48 steps. One generation produced the lemma `(a - b) * c = 0` under the parent assumptions. The task settled at revision 20 with `CANDIDATE_NOT_VERIFIED`, no replay and no parent retry. The offline audit confirmed the input, original operations, journal, policy and 96 charged steps. | `refinement/offline-check.json`, `refinement/provider-after-case.json` |
| Two-round odd-number sum | **Parent unverified.** The deployed `bounded-v3` path admitted three cycles and two generations. All five searches settled in order with 48, 2, 48, 6 and 48 steps. The two lemmas had distinct certificates and verified replays. The final parent received both and exhausted its allowance. The journal ended at revision 48 with `PARENT_REMAINS_UNVERIFIED`, 152 search steps and three replay steps. No successful parent use audit was possible. | `two-round/offline-check.json`, `two-round/incomplete-rounds.json`, `two-round/snapshots/` |
| Lost replay response | **Pass.** The fault proxy withheld the completed response. The receiver and provider were recreated against the original volumes. The same replay receipt settled the verified proof with one provider replay, four search steps and one replay step. | `replay/replay-recovery-check.json`, `replay/replay-delivery-fault.json` |

In a separate offline diagnostic, the exact generated candidate declaration compiled under the pinned Lean installation with `intro a b c _ h` followed by `rw [sub_mul, h, sub_self]`. This isolates a proof search miss within the assigned budget. The manual proof remains outside the task and journal. It supplies no verification credit. See `refinement/ManualDiagnostic.lean` and `refinement/manual-lean.log`.

The v3 audit independently reconstructed both generation receipts, distinct obstruction contexts, selection order, candidate replay records and cumulative lemma bindings. The first lemma showed that the sum over an empty range is zero squared. The second showed that the same sum is zero, with an unused natural-number binder. Both recorded plans explicitly left the induction step open. [Candidate selection](../src/omegaclaw/research_rounds.py) checks normalized wording and plan structure. Neither proposal incurred a selection exclusion. A useful next experiment would rank candidates by coverage of the unsolved induction step, retaining both verified lemmas and the exact replay and use requirements. A wording comparison alone cannot establish mathematical equivalence.

#### Interruption tests and settlement defect

The first live Omega interruption preserved the original provider attempt. On the logarithm task, the initial search exhausted 48 steps. The candidate and parent subsequently obtained certificates in 40 and four steps, respectively. The journal recorded a verified claim at revision 28. The gate rejected the final bounded audit with `artifact-unavailable`. The public operation returned `BOUNDED_REFINEMENT_REQUIRES_RECONCILIATION`. This is an **unsettled execution** and a failed acceptance case. The interruption alone does not explain the rejection.

The [MORK snapshot](../mork/backend/view.py) enumerated proof-prefixed nodes and edges. Two linked content hashes fell outside that enumeration. Rechecking the verified parent during audit publication therefore lacked the refinement and use-audit nodes. The [memory view](../src/commit_gate/state.py) retained them. The fix in `2cd3680` copies only the referenced artifact endpoints into the proof snapshot. [Dependency validation](../src/commit_gate/dependencies.py) reports an absent artifact explicitly and still refuses incomplete evidence.

- The same rejection reproduced offline with the original journal revision, rejected proposal and content-checked unpublished report. Only the isolated project’s PostgreSQL service was briefly restarted for a read-only lookup. The original journal and rejected proposal remain unchanged.
- With the correction, the original proposal validated. Changing the report bytes caused rejection without advancing the journal. A fresh fenced proposal committed the original report at revision 29 **on a disposable copy only**. The rebuilt receiver repeated this control with networking disabled. See `omega/gate-before.json`, `omega/gate-after.json` and `corrected/container-audit-recheck.json`.
- The [snapshot regression](../mork/tests/test_backend.py) checks linked evidence, unrelated-proof isolation and stability after a later field change. The MORK and commit gate tests passed **512 tests and 92 subtests** against the exact native library in the measured images.
- For the interruption follow-ups, the production receiver image and its schema initializer used `2cd3680`. The provider, native assets, installation initializer, Omega and acceptance client retained the original candidate. The receiver inventory, installed Python module hashes and provider digest were checked. This isolates the receiver change. A uniform release rebuild remains outstanding.

| Interruption | Observed behavior | Verdict |
|---|---|---|
| Omega, initial run | The original attempt survived. The final bounded audit failed after parent verification. | Failed, retained under `omega/` |
| Omega, corrected receiver | Reconnected and settled at revision 20 with the original references, budget and attempt. The new candidate was unverified. This trial exercised restart handling. The isolated journal replay above exercised the verified-parent path. | Recovery passed, `corrected/omega/` |
| Receiver, corrected image | Four unavailable observations preceded reconnection. The task settled at revision 20. The parent and candidate each used their own 48-step reservation. The original native attempt, reference and budget survived. The candidate remained unverified. | Recovery passed, `corrected/receiver/` |
| Provider, recovery disabled | The interrupted attempt had no exact cost. It consumed all 48 reserved steps with no certificate, replay or replacement attempt. The task settled at revision 8 with `INITIAL_ATTEMPT_UNVERIFIED`. | Conservative recovery passed, `corrected/provider/` |

All three corrected cases passed their identity and budget checks and independent export reconstruction. The separate focused regression run passed 130 tests. The operational recovery criteria allow an unverified mathematical outcome. The trained-provider checkpoint restoration control with recovery enabled remains a separate exercise.

#### Execution decision

**Hold the Putnam regression.** The planned prerequisite was successful live refinement. The cancellation candidate lacked a proof, and both odd-sum candidates addressed the base case while the parent still required induction. Increasing the allowance or repeating until a stochastic pass would change the interpretation of this run. Preserve these traces as failure cases for search and candidate selection. Repeat both predeclared controls on a uniform build after the fixes.

The private evidence index is `.runs/deployment-qualification/e2e-20261213t1621z/index.json`. It records each case, build identities and SHA-256 digests. The eight live tasks used the configured DeepSeek API. Monetary charges were not measured. All test containers stopped, port 8765 was released and the existing `:local` image tags were unchanged. The test images, volumes and evidence remain local for inspection. No remote CI, second-host reproduction, public push or deployment promotion was performed.

## Integration into `experiment/omega-integration-dev`

14 December 2026 · `2e6d5b2` through `60ad42b` · 11 commits

The fast-forward brings together the evidence and graph checks, provider progress tracking,
phases 1–4, deployment qualification and end-to-end recovery work described above.
The manifest check reproduced the pinned provider digest. The temporary MORK codec used
for the miniF2F run remains outside this branch.

The [production restart tests](../src/omegaclaw/tests/test_formal_v2_receiver.py) initially
failed at promotion because the reference fixture lacked a complete theorem specification
and review. The production fixture now uses trusted declaration intake, follows the assigned
proof ID and validates the stored review again after restart. The gate policy is unchanged.
The tests use controlled search and a fresh Lean replay.

The changed test files and storage tests passed 482 cases. Eight cases required both
PostgreSQL and native MORK. All eight passed together after the fixture correction,
including formal search, proof cycle and selected cycle recovery. The separate native
MORK, projector and visualizer run passed 118 tests. A final overlapping run of the
formal receiver, production cycle and trusted intake suites passed all 76 cases.
