# Persistent ATP and Mathematics-ai-atp implementation assessment

13 December 2026 · Compared with [the unified ATP brief](../../PROJECT_DESCRIPTION.md) · [Reproduction](#reproduction)

## Decision

**Use the system as a supervised, bounded research platform. Keep automatic publication of mathematical knowledge behind an additional evidence check until the gate defects below are fixed.** The strongest result is a real path from an informal claim to a replayed Lean theorem and a recoverable journal. The weakest link is turning an unsuccessful search into a better next search. There is also a serious gap between what the managed workflow checks and what the gate itself will accept.

Three results drive this judgment.

1. **The positive case is real.** I verified the December 8 export chains, replayed the original P02 proposals through the current gate, and compiled the saved parent proof locally. The only verified parent in that batch was a calibration problem solved directly. All eight evaluation problems remained open.
2. **The store can record inconsistent proof evidence.** In isolated copies, the gate promoted a claim with the wrong alignment hashes, with its review report pointer removed, and even with different claim text. Separately, it accepted a score-only verified formal state. These experiments expose validation failures. I found no evidence that the original P02 run contained a false proof or that the public API allows arbitrary proposals.
3. **The research loop spent 1,152 of 3,807 candidate search steps, or 30.3%, on three avoidable attempts.** Lean confirmed that one proposed lemma is false and two others are definitionally equal to their parent targets. Each duplicate repeated the parent's entire 384-trial sequence. The remaining candidate searches also failed to produce a replayed lemma.

The brief describes a scaffold. I evaluated behavior against its design goals, with separate findings for current defects, missing capabilities, and capabilities that exist but lack end-to-end evidence.

## Which versions and traces this covers

| Evidence | What it establishes | Limit |
|---|---|---|
| Receiver `2e6d5b2` on `experiment/omega-integration-dev` and [provider](../../../Mathematics-ai-atp/) `5d1d8e3` on `feat/small-model-training` | Current working-tree behavior, gate checks, protocol comparison, service tests | Local changes exist, especially in the provider. A tracked-files import check gave a different result. |
| [December 6 managed](../putnam-managed-2026-12-06/SUMMARY.md) and [December 7 managed](../putnam-proof-search-2026-12-07/SUMMARY.md) | Both reported 0/10 parent proofs. December 6 passed 11/11 operational checks including a retry. December 7 issued 23 native searches. | Different attempts on the same problems. Operational success measures execution. |
| [Earlier extended batch](../putnam-extended-2026-12-08/SUMMARY.md) | 0/10 parents, one replayed special case of P02 with `b = 2`. A new parent search received the lemma and exhausted its node budget. | Supplying a lemma does not demonstrate use in a completed proof. |
| [December 8 managed batch](../putnam-1109714-2026-12-08/SUMMARY.md) and [versions](../../.runs/putnam10-1109714-20261208T0523Z/versions.json) | Receiver `5576b69`, provider `1109714`, frozen GNN, live intake and research, coordinator restarts. 1/10 parents, 0/10 searched candidates. | This is the latest full research batch I found. The provider remained available through the coordinator restarts. |
| [December 10 GNN](../../../atp-bench/benchmark-traces-2026-12-10/summary.md) and [MCTS](../../../atp-bench/benchmark-traces-2026-12-10-mcts/summary.md) | GNN searched nine problems at 96 steps each and solved zero. P10 failed before search three times. MCTS searched ten after four intake retries and solved zero, with a ceiling of 512 steps. | Workbench search experiments. Both runs had zero research calls. The MCTS run used a rebuilt image. The [workbench pins](../../../atp-bench/dependencies.json) differ from both current heads. |
| [December 12 student runs](../../../Mathematics-ai-atp/runs/tactic-student/) | The trained head increased executed commands from 23 to 57 of 120. Both heads got 0/10 proofs. Two small controls replayed. | Separate policy experiment with 12 trials per task. No managed deployment result for this head. |

These batches cannot establish a backend ranking or a regression. Even the same English problem can produce different proof obligations for search. P02 used integer witnesses on December 8, [natural witnesses and casts in the later GNN run](../../../atp-bench/benchmark-traces-2026-12-10/02-1988-B1-theorem-16.lean), and [integer witnesses in MCTS](../../../atp-bench/benchmark-traces-2026-12-10-mcts/02-1988-B1-theorem-28.lean). The later GNN budget was smaller than the 104 search steps charged for the earlier success. This does not prove that increasing the budget would reproduce it.

## What works, and where the brief remains incomplete

| Design requirement | Assessment | Evidence and remaining work |
|---|---|---|
| Authoritative proof store, leases, journal, artifacts | Substantial | [Gate](../../src/commit_gate/gate.py#L208) validates a revisioned view, journals before projecting and recovers lag. [Store](../../src/commit_gate/store.py#L338) supports scoped leases, fencing, reconciliation and separate audit records. Historical consistency checks succeeded. Some important evidence can still change without invalidating the claim. |
| Persistent MORK/PeTTa metagraph | Real projection, incomplete reasoning loop | The SQLite journal is the recovery authority. [Native MORK](../../mork/backend/ffi.py) exposes a process-wide space with proof-scoped identities. [Rules](../../mork/rules/README.md) provide closure and dependency queries. The brief's logical per-proof isolation differs from physical isolation. Queryable taint does not by itself invalidate dependent claims. |
| Stable ATP adapter | Substantial, with version gaps | Both checkouts have matching formal-v2 schema files and manifest. Start, status, cancellation, bounded retry and replay exist. The provider has additional progress evidence the receiver does not follow. Exact frontier continuation is explicitly unsupported. |
| Lean execution and independent replay | Demonstrated for direct proofs | The [frozen witness builder](../../../Mathematics-ai-atp/maths_ai/formal/frozen_runtime.py#L32) checks sibling obligations. [Provider replay](../../../Mathematics-ai-atp/maths_ai/formal/service.py#L695) checks run, source, input, environment and native target where present. [Admission](../../src/mathproof/formal_v2_admission.py#L206) requires independent replay authority. The provider still hosts both operations, so a fresh compilation and separate actor should not be described as independent administrative infrastructure. |
| OR states, AND edges and exact identity | Partial | There are soundness checks in the adapter and gate, and the native MCTS graph retains child occurrences. Gate-level counterexamples, shared-discharge serialization and occurrence-scoped hashes limit the durable graph. |
| Statement alignment | Stronger in managed intake than in the gate | Claim and declaration are separate. [Intake](../../src/omegaclaw/intake_runtime.py#L589) requires reviewed exact alignment, selected definitions and implication. The gate accepts weaker evidence. Review of meaning is still a fallible step outside Lean. |
| Context compilation and obstructions | Useful root context, poor frontier context | [Packet publication](../../src/omegaclaw/obstruction_runtime.py#L64) persists content, manifest and payload before publication. Native GNN examples can reach research. Stopping reasons dominate diagnosis, and critical internal MCTS evidence is omitted. |
| Research, critics and route scheduling | Bounded workflow is real | [Scheduler](../../src/mathproof/scheduler.py#L220) has policy portfolios and several task categories. [Managed cycle](../../src/omegaclaw/cycle_runtime.py#L79) configures formal dispatch. Critics, alternative strategies and Hyperon roles have varying support outside this path. No evidence of an autonomous multi-round portfolio in the reviewed batch. |
| Verified lemma reuse and dependency tracking | Narrow implementation | Verified same-proof reuse, an actual-use audit and recovery exist. One dependency is supported in controlled refinement. MCTS reuse is explicitly disabled. A verified library shared across proofs and maintained transitive validity remain gaps. |
| Model guidance and learning | Working experimental components | Frozen policy retrieves library and local candidates. MCTS has selection, widening, replay and optional PLN. No populated PLN counts in the ten December 10 MCTS attempts. The student result measures action acceptance with very limited training diversity. |

## Confirmed defects in order of consequence

### 1. The gate can promote a different informal statement with genuine Lean evidence

**Priority P0.** The brief requires exact statement alignment before verification. [Reviewed alignment selection](../../src/commit_gate/validate.py#L1130) checks lifecycle and verdict. [Claim promotion](../../src/commit_gate/validate.py#L1267) checks a common certified declaration, independent replay and environment. [Artifact checking](../../src/commit_gate/artifact_refs.py#L51) traverses claims, certificates and replays, but does not validate the alignment report against the literal claim and declaration. The [general reviewer](../../src/alignment/reviewer.py#L188) can associate `aligned` with a reformulation as well as an exact relation.

I submitted the real P02 event sequence through **fresh gates and fresh leases** with read-only access to the exported artifacts. The unmodified sequence reproduced the original revision 10 hash. Each row below changed just one condition before submission. The test never rewrote the saved journal.

| Experiment | Observed result |
|---|---|
| Change the alignment's statement hash or source hash | Each variant reached revision 10 with the claim promoted |
| Omit the alignment report pointer | Promotion still accepted |
| Replace the initial claim text with “For every integer n, n < n.” and leave its old references | Promotion still accepted for the different text |
| Change the statement hash using a reviewer lease after promotion | Accepted at revision 11, with no invalidation |
| Change the replay's `sorry_detected` flag to true | Rejected at the replay step, leaving revision 7 intact |

**Scope.** The text substitution models an inconsistent creation proposal. [Managed intake](../../src/omegaclaw/intake_runtime.py#L416) independently compares the claim with the specification, and [offline coverage](../../src/omegaclaw/coverage_probe.py#L53) can compare an expected input. Those checks reduce exposure. They do not implement the required invariant at the sole writer. The [receiver status](../../src/omegaclaw/service.py#L630) derives `formal_verified` from the claim status.

**Repair.** At promotion, verify literal bytes, theorem specification, review report, claim and declaration IDs, source bytes, environment and the exact relation as one consistent chain. A reviewed nearby theorem can keep its own certificate. Make accepted review bindings immutable, or require an explicit superseding event that invalidates dependent status. Recheck the same chain during reuse and reconstruction. Preserve old events and append any corrections. Run every variant above as a negative regression test.

### 2. Formal states and tactic edges can contradict the evidence

**Priority P0.** The [arity validator](../../src/commit_gate/validate.py#L445) compares a declared count and the edges in one proposal. The [executor validator](../../src/commit_gate/validate.py#L514) checks explicit closure relationships. The [score check](../../src/commit_gate/validate.py#L609) records closure targets on field updates and misses status seeded at creation. The [immutable field list](../../src/commit_gate/transitions.py#L147) names `exact_hash` while formal-v2 persists `exact_state_hash`.

All the following were accepted by a real gate with an authorized formal worker and an empty in-memory journal.

- Create a `lean-verified` formal state carrying a GNN prior and no tactic, certificate or replay.
- Mark a Lean-rejected tactic `closed` with a diagnostic pointer. Associate an accepted tactic with state A but add its closure edge to state B.
- Give a tactic produced IDs different from its required targets, or declare Boolean `False` as zero arity.
- Reassert an existing one-child tactic in a second proposal and add another child at index zero. Each proposal satisfies the local count independently.
- Overwrite `exact_state_hash` with a formal worker's field update.

The ordinary one-child declaration with its required edge omitted **was rejected**. In additional copies of P02, removing every explicit leaf closure edge or clearing nonempty produced-ID arrays while retaining the required edges still allowed promotion. The certificate and Lean proof remained valid in these tests. This establishes an inconsistent graph. Claim promotion still required separate evidence.

**Repair.** Check the resulting graph and the bound provider result together. Require a nonnegative integer arity, one ordered child list matching the occurrence IDs and the complete set of required edges, and the correct source for every closure. Derive state closure from a finite successful branch with all children discharged. Preserve open alternatives and distinguish candidate closure from independent replay. Freeze the actual protocol fields. An identical replay of an existing tactic must be idempotent.

### 3. Graph dependencies can drift after verification

**Priority P0 for use as a knowledge base.** In the P02 copy a leased `llm-research` worker added a conjectural claim and a `DEPENDS_ON` edge from the already verified parent. Revision 11 was accepted without a status change. The [authority and endpoint rules](../../src/commit_gate/validate.py#L185) allow claim-to-claim dependencies. [Affected-claim traversal](../../src/commit_gate/validate.py#L956) tracks certificate and alignment paths but does not walk the dependency cone.

A speculative route and an actual dependency of a compiled proof have different meanings. The test changed the graph while preserving the Lean proof term. [Controlled reuse](../../src/omegaclaw/lemma_reuse.py#L45) has stronger checks, and the [evidence report](../../src/omegaclaw/evidence_report.py#L124) explicitly states that dependency closure is incomplete.

**Repair.** Distinguish proposed, supplied and actually used lemmas in typed relations. Require validated use receipts or compiler evidence for proof dependencies. Bind the dependency versions to the certificate. A changed or withdrawn dependency must trigger a durable validity decision for every affected descendant before it is reused. Test branching dependencies, cycles, restoration after a crash and an unrelated claim that should stay valid.

### 4. The provider can strand an attempt or refuse a finished retry

**Priority P1.** These are two different defects, reproduced with the provider's controlled backend in temporary stores.

- **Stagnation settlement.** [HybridReasoner](../../../Mathematics-ai-atp/maths_ai/hybrid_reasoner/joint_inference.py#L641) can stop after quiet rounds. [The mapping](../../../Mathematics-ai-atp/maths_ai/formal/backends.py#L58) emits `stagnation`, which is absent from both [the termination type](../../../Mathematics-ai-atp/maths_ai/formal/contract.py#L33) and [the disposition lookup](../../../Mathematics-ai-atp/maths_ai/formal/results.py#L134). Injecting this outcome through the service caused a `KeyError` during settlement. The task ended, while the published status stayed `running`. This feature defaults to disabled. It does not explain the December 10 failures. Map it to a supported reason with the stagnation details retained, or version the contract at both ends. A serialization fault must settle conservatively or enter explicit reconciliation.
- **Retry race.** The [service](../../../Mathematics-ai-atp/maths_ai/formal/service.py#L472) publishes `finished` before the task's completion callback removes it from the active registry. [Retry](../../../Mathematics-ai-atp/maths_ai/formal/service.py#L603) checks membership. I observed a done task, a finished record and HTTP-style 409 `run-active` together. After yielding once, retry succeeded. This also failed the existing [lifecycle test](../../../Mathematics-ai-atp/maths_ai/formal/tests/test_lifecycle_settlement.py#L177). Make ownership transition atomic from the caller's perspective. Test immediate and concurrent retries, cancellation and provider restart against the same remaining allowance.

### 5. Shared discharge becomes an invented tactic record

**Priority P1 for evidence fidelity.** [MCTS proof traces](../../../Mathematics-ai-atp/maths_ai/hybrid_reasoner/hypergraph.py#L723) represent a goal solved by a shared assignment with an obligation key and `discharged: true`. Such a child has no independent command. Passing this shape to [formal-v2 graph conversion](../../../Mathematics-ai-atp/maths_ai/formal/results.py#L52) produced an empty goal, an empty tactic label and a `lean-accepted`, zero-child, closed edge. Missing `subgoals` also defaults to an empty list.

This is a conversion test. It does not show that the benchmark accepted an invalid theorem. Preserve the child slot and represent discharge explicitly, with the assignment and replay step that discharged it. Reject incomplete ordinary trace entries. Test a proof where solving one obligation discharges another, including reconstruction after restart.

### 6. Proof export can exceed its own client's limits

**Priority P1 for long runs.** The [exporter](../../src/omegaclaw/service.py#L837) hex-encodes the contents of every referenced artifact inside one JSON bundle. The [HTTP adapter](../../packages/persistent-atp-client/src/persistent_atp_client/adapters/http.py#L27) accepts 24 MiB for the base64 envelope and the [client](../../packages/persistent-atp-client/src/persistent_atp_client/client.py#L321) accepts 16 MiB decoded. P07 and P08 were 19,250,123 and 20,937,691 bytes before base64. Both exceed both applicable limits after encoding. Both original observers failed, and recovery retrieved the same exports without repeating mathematical work.

Use a small root manifest with content-addressed chunks, per-chunk validation, totals and resumable download. Test a clean client against these two exports, missing and corrupted chunks, and a larger synthetic proof. Raising one of the two limits alone leaves the other failure mode in place.

## Where proving effort is lost

### Native search evidence stops short of the persistent graph

I used the current [export checker](../../src/omegaclaw/export.py#L48) on all ten [December 8 exports](../../.runs/putnam10-1109714-20261208T0523Z/), checked each head against its retained offline record, followed search summary addresses, and reconciled charges per task. The totals below come from [trace_counts.py](trace_counts.py).

| Layer | Measured result | Interpretation |
|---|---|---|
| Recovery and storage | 10/10 settled after coordinator restart, 185 journal events, 265 artifact entries | Good evidence of durability for this failure boundary. Hash continuity checks internal consistency. |
| Exploration | 20 searches, 2,220 model calls, 2,827 native nodes, 7,353 trials | 4,225 Lean errors (57.5%), 321 unchanged (4.4%), 2,807 executed (38.2%). Executed includes steps that leave the theorem just as hard. |
| Accounting | 3,560 parent and 3,807 candidate search steps, plus 14 independent replay steps | The 7,367 search charge includes 14 in-search verification commands for P02 in addition to recorded trials. Independent replay is a separate charge. |
| Canonical provider results | 19 exhausted results each contain one open root, zero tactics and zero provider obstructions. The success contains 14 states and 14 tactics. | Native attempts survive in artifacts. The canonical graph is chiefly a record of the winning path. |
| Committed graph | 20 run and checkpoint creations, 53 formal state creations, 14 tactics, 13 required-child links, four closure links, 19 receiver-created obstructions | The 53 states include 20 preparation roots. They cannot be compared one-for-one with native search nodes. All committed tactic records came from the single successful proof. |
| Research | Nine generations, 27 speculative hypotheses, 13 candidate claims, ten candidate searches, zero candidate certificates | No refined parent attempt in this batch. Six problems hit the candidate cap, P04 ran out of eligible candidates and P06/P10 produced only procedural advice. |

The brief permits large traces in hashed chunks. Storage in an artifact is appropriate. The gap is that a later worker cannot reliably retrieve a particular failed child with its complete context, antecedent commands, open siblings and diagnostic, or resume that branch.

- [Result construction](../../../Mathematics-ai-atp/maths_ai/formal/results.py#L135) emits a proof tree on success and a root otherwise. For source requests the [display value](../../../Mathematics-ai-atp/maths_ai/formal/service.py#L486) may be just a declaration name. The receiver improves this by fetching the [admitted root target and locals](../../src/mathproof/formal_v2_admission.py#L65). It then synthesizes `resource` or `search-policy` [at that root](../../src/mathproof/formal_v2_admission.py#L148). Preserve the operational reason, but attach separate evidence for likely missing premises, representation problems, elaboration failures or poor action choice.
- The [GNN observation reader](../../src/mathproof/search_observations.py#L94) selects up to six examples by default, favoring contextual occurrences, errors and distinct families. That can miss the closest useful branch. The [MCTS reader](../../src/mathproof/search_observations.py#L14) returns aggregate counters and an empty examples array even when the provider includes trial observations.
- The current provider constructs an [occurrence graph](../../../Mathematics-ai-atp/maths_ai/hybrid_reasoner/obligation_progress.py) with ordered slots, sibling effects and replay inspections. It stores a [progress reference inside the summary](../../../Mathematics-ai-atp/maths_ai/formal/service.py#L530), potentially pointing to [more pages](../../../Mathematics-ai-atp/maths_ai/formal/progress_artifacts.py#L15). The [receiver](../../src/omegaclaw/formal_runtime.py#L575) and [export traversal](../../src/omegaclaw/export.py#L23) follow the result's explicit artifact list. They do not recursively retain those progress pages or the nested environment evidence. A self-consistent export can therefore omit information needed for offline diagnosis. Add a typed, bounded manifest of transitive references and verify it with the provider offline.
- [Checkpoints](../../src/omegaclaw/formal_runtime.py#L400) start as empty nodes linked to display roots. [Admission](../../src/mathproof/formal_v2_admission.py#L168) replaces the run's root without moving that checkpoint frontier. [Provider capabilities](../../../Mathematics-ai-atp/maths_ai/formal/service.py#L188) explicitly set `frontier_resume` to false. [Resume](../../src/mathproof/maths_ai_http.py#L469) reobserves or retries the original input within the remaining allowance. A [separate checkpoint store](../../src/mathproof/frontier_checkpoint.py) exists. Its presence does not make these deployments resumable.
- The provider's [exact hash](../../../Mathematics-ai-atp/maths_ai/formal/results.py#L75) binds the run, attempt, input, environment, path and printed goal. It distinguishes occurrences but cannot identify the same Lean state across runs. The receiver correctly disables transposition for it. Keep this occurrence ID and add a separate versioned identity covering raw target, ordered local declarations and values, metavariable assignments, universe constraints and environment. Use semantic similarity only to suggest comparison. The new [rejection cache](../../../Mathematics-ai-atp/maths_ai/hybrid_reasoner/joint_inference.py#L1617) uses a [model fingerprint](../../../Mathematics-ai-atp/maths_ai/data_models/proof_components.py#L150) and command. Test different live contexts with the same normalized view before treating rejections as transferable. This creates a risk of missed actions. I did not observe a false closure here.

### Which research steps were useful

[ReviewControls.lean](ReviewControls.lean) contains independent controls compiled with local Lean 4.10.0-rc1 and Mathlib. I wrote these to diagnose the search. They are excluded from the system's proof count.

| Case | Evidence and diagnosis | Specific next capability |
|---|---|---|
| [P01 binary operation](../putnam-1109714-2026-12-08/p01-binary-operation.md) | The parent follows by instantiating `h (op b a) b` and rewriting with `h b a`. The searched candidate asserted `op (op a (op b a)) a = b`. XOR satisfies the hypothesis and refutes that candidate. Its exact alignment to its own statement was compatible with its being false. | Try bounded local-hypothesis instantiations and rewrites. Run small finite-model checks before spending a full candidate budget. A counterexample to a proposed lemma says nothing by itself about the parent. |
| [P02 witnesses](../putnam-1109714-2026-12-08/p02-positive-integer-witnesses.md) | The [saved proof](../../.runs/putnam10-1109714-20261208T0523Z/P02/parent-replay.lean) selects 1, a−1 and b−1, splits all conjuncts, and uses positivity, omega and ring. I obtained the [recorded](../../.runs/putnam10-1109714-20261208T0523Z/P02/parent-replay.json) axiom set of propext, Classical.choice and Quot.sound. | Preserve as a direct-search control. A separate reuse control must need and demonstrably use the candidate. |
| P03–P05 | P03 separated associativity and commutativity but the second formalization hit an undeclared universe, also seen in P01. P04 largely restated the parent using an intersection instead of disjointness. P05 isolated one direction and proposed a bound without a checked route to the equivalence. | Repair local elaboration errors in place. Require a proposed dependency to name the parent subgoal and the exact use it enables. |
| P06, P07 and P10 | P06 and P10 stopped on procedural advice. P07 generated a helpful dyadic block lower bound after a weaker partial-sum bound. Neither was proved. A constant positive lower bound on partial sums alone is compatible with convergence. | Dispatch procedural moves to a bounded experiment, premise query or reformulation worker. Split the block estimate into a base, a parent-to-children sum inequality and an induction step. |
| [P08 parity](../putnam-1109714-2026-12-08/p08-parity-and-counting.md) and [P09 indexed sums](../putnam-1109714-2026-12-08/p09-indexed-representation.md) | Lean proved equality of the respective parent and candidate propositions by `rfl` for P08 candidate 2 and P09 candidate 1. The ordered tuples of proposed code, parent index, outcome and pending-goal count match the parent's 384 trials in both cases. | Deduplicate elaborated propositions against the parent and prior candidates before dispatch. Permit an intentional retry only with a recorded change in premises, policy or budget. Do not merge states on textual similarity. |

The [current selection rule](../../src/omegaclaw/candidate_fallback.py#L44) compares whitespace-normalized candidate strings within the batch and [takes the first eligible unused item](../../src/omegaclaw/candidate_fallback.py#L120). It does not require relative novelty, a small-model check or an executable plan for using the result. The [public policy](../../packages/persistent-atp-client/src/persistent_atp_client/models.py#L78) caps the bounded workflow at one research generation, two candidates and two parent attempts. The [parent path](../../src/omegaclaw/refinement_runtime.py#L109) allows one verified dependency, [within the same proof](../../src/omegaclaw/lemma_reuse.py#L45). [MCTS reuse](../../src/omegaclaw/formal_runtime.py#L214) fails closed pending qualification.

This explains why additional research calls alone are a weak next experiment. A [December 5 binary-operation run](../omegaclaw-binary-operation-full-trace-2026-12-05.md#L74) supplied a verified lemma, yet both 96-trial parent sequences matched. The [primitive triple analysis](../../trace-export/e2e-primitive-triple-analysis.md#L822) separately records complete local work without a managed certificate. The missing capability is to turn a useful mathematical suggestion into checked subgoals and a replayable parent construction. Record lemma delivery even on unsuccessful parents. The [current report](../../src/omegaclaw/evidence_report.py#L78) only looks for reuse inside the verified branch, so its `reuse_supplied` flag can hide a failed attempt with a supplied lemma.

### Inner loop and model quality

Both December 10 trace directories report zero research calls in every evidence file. Of 12 GNN submissions, nine reached search. Of 14 MCTS submissions, six of the initial ten and all four retries reached search. One must measure intake success separately from search success and account for retry cost.

**MCTS.** The ten searched attempts used 5,076 steps out of 5,120. The arithmetic reconciles to 10 root admissions, 4,829 original tactic calls and 237 internal replay calls. Of the original calls, 3,262 were rejected (67.6%), nine were resource-limited and 1,558 produced accepted edges. Nine attempts stopped on steps, P07 stopped on nodes at 468 steps. The longest attempt took about 82 seconds of a 600-second allowance. Increasing the wall limit alone would not address those stops.

Only P01, P02 and P09 recorded internal replay attempts, totaling 27 attempts and 56 reported conflicts. Their last internal replay status was `budget`. These attempts compose search evidence. Independent certificate replay is a separate stage. Seven problems did not reach that stage. Investigate proposal relevance and productive branching on those seven. For the other three, retain conflict causes by obligation and compare a reserved replay allowance against the shared budget. The text exports show 160 of 5,076 issued steps. Aggregate counts are useful, but 16 samples per search do not support conclusions about the full distribution of individual commands. See [P01's attempt](../../../atp-bench/benchmark-traces-2026-12-10-mcts/01-2001-A1-theorem-37-attempt.txt).

**Frozen GNN.** In the December 8 reports, bare `simp` accounts for 780 errors, `rfl` for 354, `omega` for 149 and `gcongr` for 115. These are counts across states, not necessarily redundant calls. The [current frozen policy](../../../Mathematics-ai-atp/maths_ai/accepted_gnn/flat_policy.py#L93) retrieves a large library pool and decodes an action for each selected tactic family. The [search](../../../Mathematics-ai-atp/maths_ai/accepted_gnn/best_first.py#L70) expands the focused goal, orders candidates by accumulated negative log probability and expands accepted open children immediately. This is a different implementation from the December 8 budget-paced policy. Test multiple local argument bindings, equality orientation and hypothesis instantiation, alongside applicability filters and a reserve for deeper states. Keep all children of accepted actions even when their scheduling priority is low.

**Student.** [The student head](../../../Mathematics-ai-atp/maths_ai/tactic_student/policy.py#L133) ranks a learned inventory of action templates. The [ablation](../../../Mathematics-ai-atp/runs/tactic-student/ablation-loto.json) has eight folds, 13 states and 27 templates. The trained model beats the marginal and shuffled controls on the recorded ranking metrics. But 40 of its 57 accepted commands were `intro`, 15 were `simp` and two were `aesop`. A non-opener is also not necessarily progress. No benchmark proof was verified. In particular the 12-trial setting cannot reproduce the observed 14-command P02 path verbatim. The [training notes](../../../Mathematics-ai-atp/docs/tactic_student.md) describe further mitigations and a blocked external pilot. No evidence here establishes a deployed gain from them.

Measure productive steps by subsequent replayable descendants, solved obligatory children and progress beyond binder introduction. Track proposal validity, useful local-argument coverage, repeat rate by exact state, conflict rate, cost per verified parent and time to independent replay. Use family-separated development and evaluation splits. P01/P02 are controls. The reviewed suite is small and repeatedly inspected, so future generalization claims need a new untouched set.

### Reproducibility is already affecting interpretation

1. [The receiver release manifest](../../deploy/runtime-manifest.json#L57) starts from provider `a0e35e0` with a patch inventory. The December 8 scheduling change exists as an [untracked patch](../../patches/mathematics-ai-atp/frozen-expansion-schedule.patch) here. The checked-out provider's best-first file does not contain that policy. The package pin alone cannot identify the active HTTP service. Record the actual image, patch hashes, effective policy, model, compiled dependencies and source bytes with each trial.
2. I reproduced an import failure using tracked files from provider `5d1d8e3`. [The student](../../../Mathematics-ai-atp/maths_ai/tactic_student/policy.py#L11) imports `LiveCandidate` from `flat_actions`. In that commit the class is defined in `flat_policy`. Local modifications move it. The default smoke corpus, benchmark JSON and controls are also untracked, as is the package-data change in the provider working tree. Check a clean wheel and invoke the student CLI from outside the checkout before distributing it.
3. [Current evidence reporting](../../src/omegaclaw/evidence_report.py#L124) marks dependency closure and universe metadata incomplete. P01 and P03 had unknown-universe diagnostics. Preserve original declaration headers, universe binders, imports and names from Lean elaboration and run a cheap elaboration check on revised candidates. Reviewer confidence cannot repair a missing binder.

## What to fix first

I would keep the current small benchmarks as diagnostic controls and defer a larger training or inference budget until the first three priorities are measurable. These are proposed release criteria.

| Order | Owner and deliverable | Evidence required to move on |
|---|---|---|
| 1 · P0 | Receiver gate, alignment, dependency and graph validation | Preserve P02 and reject every inconsistent variant in [the gate probe](gate_checks.py) with a typed reason and no revision advance. Also cover ordinary creation, updates, repeated proposals and reconstruction. Test a five-child proof with a missing middle child, reordered IDs, a cyclic justification and one open sibling. A rejected branch must leave other alternatives available. |
| 2 · P1 | Provider settlement, trace conversion and cross-repository evidence transport | Every supported stop reason reaches a terminal record or explicit reconciliation. A finished attempt can be retried immediately and concurrent retries admit at most one new attempt. Preserve shared discharges without synthetic tactics. Download P07 and P08 through the normal client. With the provider offline, traverse all referenced progress pages, environment records and diagnostics and detect a missing page. |
| 3 · P1 | Research selection and local proof construction | Reject the false P01 candidate with a witness, identify the P08/P09 duplicates after elaboration and charge none of the three as fresh searches. Discover and replay P01 from its local hypothesis within the old budget, without supplying my proof. Give a bridge candidate an explicit parent goal, proposed use and remaining obligations. Record the cost of filtering. |
| 4 · P2 | Provider frontier and receiver checkpoint integration | Kill the ATP process mid-branch, then restart both services. Reconstruct and validate the target, context, command prefix, ordered sibling occurrences, open alternatives and remaining allowance. Verify that continued work starts from the saved frontier. A changed environment or corrupt checkpoint must block reuse. Account separately for reconstruction and new work. |
| 5 · P2 | Outer loop and verified reuse | Demonstrate two successive research decisions driven by different failed states, followed by a replayed parent using two verified lemmas. Inspect actual dependencies. Run the same task with each lemma withheld. Repeat across a restart and test transitive invalidation. Qualify each search backend separately before enabling reuse there. |
| 6 · P3 | Benchmark owner and model authors | Build from clean, pinned inputs. Compare direct search, current research, improved research and the student on identical elaborated statements, premises, environments, seeds and total allowances. Publish costs including intake retries and replay, plus per-problem outcomes on an untouched set. |

**The decisive experiment** is a theorem whose first search makes partial progress, whose exact remaining obligation prompts a useful lemma, and whose resumed parent proof demonstrably depends on it. Compare that run with equal-cost fresh search and with a restart that deliberately discards the frontier. This separates the value of research from the value of persistence. A successful restart alone measures reliability. A verified parent that uses the learned result measures the capability the project is aiming for.

## Verification results

| Check on the available working trees | Result | Interpretation |
|---|---|---|
| Receiver full configured pytest suite, Python 3.13 | 2,425 passed, 131 skipped, 4 failed, 152 subtests passed | The four failures are explained below. |
| Receiver validation, gate, soundness and formal-state schema subset | 111 passed, 13 subtests passed | Includes [five children, omission, failure and score checks](../../src/commit_gate/tests/test_validate_proposal.py#L92), [expired leases](../../src/commit_gate/tests/test_gate.py#L266), [environment drift](../../src/commit_gate/tests/test_soundness_gates.py#L419) and [separate identity fields](../../src/mathproof/tests/test_formal_state_schema.py#L42). Passing these examples is compatible with the additional counterexamples above. |
| Native MORK, projector and visualizer with the local FFI library loaded | 117 passed, 57 subtests passed | Evidence for this native build. This does not exercise every production integration. |
| Provider formal, inner-loop efficiency, student and obligation-progress tests, Python 3.11.13 | 152 passed, 15 skipped, 1 failed | The immediate retry race reproduced in the service probe. This is a selected suite. |
| Local Lean 4.10.0-rc1, commit `3b58e06` | P02 and all four [controls](ReviewControls.lean) compiled | P01's direct proof uses no axioms. Local compilation does not establish byte-identical historical dependencies. |

The suites overlap. Counts should be read per row. Skipped tests give no assurance about the disabled paths.

- Three [intake cases](../../src/omegaclaw/tests/test_production_intake.py#L134) expected two model calls and observed three. The inputs have a string in a Boolean field, a string in an array field or empty reasoning. All three reached review-needed status without a search POST. The [reviewer](../../src/alignment/reviewer.py#L137) treats malformed evidence as retryable and the [recovery tests](../../src/omegaclaw/tests/test_alignment_recovery.py#L28) explicitly cover two review attempts. Pin the retry limit for one-attempt tests and separately assert the expected call count for malformed and valid nonexact reviews.
- One [stale revision case](../../src/omegaclaw/tests/test_receiver_provider_io.py#L194) observed the expected failure phase but expected the old summary wording. [The current receipt](../../src/omegaclaw/research_receipts.py#L104) includes a structured stale-authority code. Assert that code and retain the checks on leases and candidate commits. Assertions after a failing check were not evaluated.
- The [provider retry failure](../../../Mathematics-ai-atp/maths_ai/formal/tests/test_lifecycle_settlement.py#L177) is a state transition problem. Retain the immediate retry test. A client-side sleep can conceal the race.

## Reproduction

Run from the receiver root with the paired checkouts, existing virtual environments and retained local evidence. These scripts are diagnostic and print observations. Successful script exit does not mean that the implementation passed an invariant. The gate uses temporary in-memory journals. The provider probe uses a test backend and temporary directories. The trace reader needs the December 8 exports in `.runs` and uses the sibling workbench and student directories when available.

```bash
review="$PWD/docs/implementation-assessment-2026-12-13"
export PYTHONDONTWRITEBYTECODE=1 PYTHON_DOTENV_DISABLED=1
export PERSISTENT_ATP_FORMAL_SOURCE="$(realpath ../Mathematics-ai-atp)"
export TIKTOKEN_CACHE_DIR="$PWD/tmp/dockerization/installed-release-final/tokenizer"
PYTHONPATH=src:packages/persistent-atp-client/src .venv/bin/python -B "$review/trace_counts.py"
PYTHONPATH=src:packages/persistent-atp-client/src .venv/bin/python -B "$review/gate_checks.py"
(cd ../Mathematics-ai-atp && PYTHONPATH=. .venv/bin/python -Bu "$review/provider_checks.py")
```

The [provider probe](provider_checks.py) intentionally emits the currently unhandled `stagnation` result. Inspect the logged exception and the final status. Timing of the retry observation can vary.

```bash
proof="$PWD/.runs/putnam10-1109714-20261208T0523Z/P02/parent-replay.lean"
(
  cd ../Mathematics-ai-atp/lean_project || exit 1
  export LEAN_PATH="$(find "$PWD"/.lake/packages -type d -path '*/.lake/build/lib' | paste -sd:)"
  lean --version
  lean "$proof" && lean "$review/ReviewControls.lean"
)
```

The following test commands use the same shell variables. Some service tests need local sockets.

```bash
.venv/bin/python -m pytest -q --tb=short -p no:cacheprovider --durations=8
.venv/bin/python -m pytest -q --tb=short -p no:cacheprovider \
  src/commit_gate/tests/test_validate_proposal.py src/commit_gate/tests/test_gate.py \
  src/commit_gate/tests/test_soundness_gates.py src/mathproof/tests/test_formal_state_schema.py
(
  export MORK_LIBRARY="$PWD/.mork-ffi-src/PeTTa/mork_ffi/target/release/libmork_ffi.so"
  LD_PRELOAD="$MORK_LIBRARY" .venv/bin/python -m pytest -q --tb=short -p no:cacheprovider \
    mork/tests mork/projector/tests mork/visualizer/tests
)
(
  cd ../Mathematics-ai-atp || exit 1
  PYTHONPATH=. .venv/bin/python -m pytest -q --tb=short -p no:cacheprovider \
    maths_ai/formal/tests tests/test_inner_loop_efficiency.py \
    maths_ai/tactic_student/tests maths_ai/gnn_inference/tests/test_obligation_progress.py
)
```

**Scope of conclusions.** I inspected the local checkouts and retained run artifacts. I did not start a fresh live model benchmark, rebuild the deployed stack or independently reproduce the full historical environment. Some links point to local, untracked evidence or sibling repositories. The isolated negative cases establish what these components accept under the tested authority. They do not establish public reachability or invalidate any original Lean theorem. I made no changes to application code, saved journals or proof artifacts.
