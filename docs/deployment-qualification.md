# Deployment qualification for Persistent ATP phases 1–4

**Proposed acceptance specification · 13 December 2026 · revision 1**

**Status — blocked before deployment.** Two integration gaps prevent the current release scripts from exercising the paired phase 4 code. The release assessor also needs supplemental evidence for two research rounds. No live deployment has been assessed against this specification.

The decision this specification supports is whether a named installation can accept a theorem through Omega, search and replay it under bounded resources, preserve valid evidence across failures and report only what the journal establishes. A separate benchmark measures whether these features improve solve rate.

For local qualification, pass three entry checks and 20 controls on one isolated installation of the paired builds, using fresh state for each independent case. Release qualification adds a second host and remote CI. The extra phase checks and the example budgets below are proposed here. The repository's existing release workflow covers only part of the specification.

[Entry checks](#1-candidate-and-entry-checks) · [Mandatory controls](#3-mandatory-controls) · [Execution guide](#5-execution-guide) · [Decision rule](#6-evidence-and-decision-rule)

## 1. Candidate and entry checks

The assessed source baselines are the local `feat/atp-phase4-research` branches. Record the **actual** qualification commits after packaging or harness changes. Keep the following revisions as the comparison points.

| Checkout | Phase 4 baseline |
|---|---|
| Receiver, client and Omega integration | `15503b215ac03614192cf3e2d4fc2ef53840ce56` |
| Mathematics-ai-atp provider | `2a246104903081298659235bd704434f7665a4ec` |

| ID | Finding at baseline | Required evidence before proceeding |
|---|---|---|
| Q0.1 | The [runtime manifest](../deploy/runtime-manifest.json) selects provider `a0e35e090c14bd36147ca651aebdae5c4f771495`. The [build](../deploy/build-assets.py) fetches that revision and applies ordered patches. It never copies the adjacent working tree. The existing manifest passes its own input check. | Package the intended provider through a reproducible pin or reconciled patch series. Preserve the constructed-action, guard and replay behavior required by the native tests. Check the lockfile, patch inputs and final file hashes **inside the built provider** against the reviewed target. Explain every difference, including any local policy or retrieval edits. A matching receiver inventory alone cannot prove provider identity. |
| Q0.2 | [The acceptance task builder](../src/omegaclaw/probe_inputs.py) emits `bounded-v1` for a v3 policy with three parent attempts and two generations. [Omega](../src/omegaclaw/frameworks/tasks.py) rejects those limits under v1. | Verify v1, v2 and v3 round trips through the packaged client. For v3 verify that the Omega frame carries `bounded-v3`, `max_cycles=3` and `max_research=2`. The receiver must admit version 3 with identical allowances and budgets. Reject mismatches before model or search work. |
| Q0.3 | [The release assessor](../src/omegaclaw/release_qualification.py) requires one candidate, two parent attempts and one research generation. The [v3 assessor](../src/omegaclaw/round_evidence.py) accepts successful runs after either round. | Keep the existing one-round release control. Add a separate two-round assertion over the original operations, checked export and generation receipts. A successful early exit cannot satisfy the two-round case. |

Q0.1 blocks claims about the paired provider. Q0.2 blocks v3 through the standard acceptance client. Q0.3 blocks a complete phase 4 sign-off using the existing release verdict alone. Independent storage, reference and negative controls may proceed.

## 2. Runtime boundary and isolation

Use the full CPU stack in [compose.full.yaml](../compose.full.yaml) on Linux amd64 with AES/SSE2, Docker BuildKit and Compose. Use the [deployment guide](../deploy/README.md) for installation. The production receiver runs Python 3.13 and the provider runs Python 3.11. The baseline uses Lean 4.10.0-rc1, `Init,Mathlib`, deployment `constructed`, profile `constructed-best-first-v1` and `simp-prefix` reuse. Record the actual settings and hashes.

| Boundary | Authority and required observation |
|---|---|
| Acceptance client → Omega → receiver | The client sends a managed WebSocket task. Omega persists its workflow and submits through the HTTP SDK. Correlate the input frame, task, operation, event cursor and terminal delivery. |
| Receiver → gate → storage | Only fenced proposals through `CommitGate` change proof state. SQLite holds the hash-chained journal. PostgreSQL holds content-addressed artifacts. Lease and scheduling audit events must leave the proof revision unchanged. |
| Receiver → formal provider → Lean | The provider persists its own runs and attempts. Match the installed binding, model, search policy, source and environment to the exact independent replay. Only the gate can promote the aligned claim. |

Use a separate `atp-acceptance-*` project, fresh writable volumes and a new evidence directory per independent case. Reuse those volumes only for restarts **within** a case. A verified, read-only model cache may be shared. Serialize cases on the same host port. Isolate the Docker builder or reserve the local image tags so another build cannot replace the candidate mid-run.

Before live work, record the model endpoint and model ID, task timeout, maximum model calls or spend, and stop conditions. Use runtime secrets. Keep keys, database credentials, bearer tokens and secret-bearing Compose output out of retained reports. Collect the original evidence in restricted storage and create redacted copies for sharing. Never inject faults into a shared service.

## 3. Mandatory controls

Run the stages in order where they depend on each other. Every row needs a named input, expected result, observed result and retained evidence. A controlled model can establish a deterministic transition. Only a deployed, unmodified live run can establish that the live model took it.

### Q1 · Installation and basic operation

| ID | Exercise | Pass condition |
|---|---|---|
| Q1.1 | Build and start the isolated reference stack, then build the full candidate. | Reference checks pass. Extract `/opt/atp/runtime-source.json` by immutable image ID for `native-assets`, `receiver`, `provider`, `receiver-production`, `acceptance` and `omega`. All match the declared inventory. Record the PostgreSQL digest separately. Q0.1 also passes. |
| Q1.2 | Run the native and PostgreSQL gates in the [release workflow](../.github/workflows/release-acceptance.yml). | All required Rust, MORK FFI, provider and controlled Mathlib reuse scopes execute without skips. Enforce [per-file native minima](../src/omegaclaw/release_qualification.py), including five reuse cases. The storage job executes at least 15 store, three schema and one gate integration tests against PostgreSQL. |
| Q1.3 | Start installation, assets, schema, provider, binding, receiver and Omega. Repeat startup on the same volumes. Try a mismatched binding in an isolated copy. | Initialization succeeds, provider probe and receiver `/ready` pass, and Omega connects. The second start retains identity. Changed environment or model pins prevent admission. A liveness response alone is insufficient. |
| Q1.4 | Submit [truth](../fixtures/proof_probe/truth.json), [conjunction](../fixtures/proof_probe/conjunction.json), [false control](../fixtures/proof_probe/false_control.json) and a deliberately step-limited case. | Both positives verify. The false control remains unverified. Exhaustion must reach native search, consume the declared limit and settle with the correct termination. A transport error, review refusal or unavailable backend cannot count as exhaustion. Retain the exact literal target and checked export for each. |

### Q2 · Phase 1 integrity

| ID | Exercise | Pass condition |
|---|---|---|
| Q2.1 | Verify a polymorphic theorem with a used and an unused supplied declaration in the compiler control. Separately run a managed parent with audited reuse. | Compiler evidence binds the exact header, source hash, universe parameters and constants of the type and proof. The unused name is absent from the proof constants. Managed promotion requires exact reviewed alignment, independent successful replay, no `sorry` and actual use of every required lemma. |
| Q2.2 | Submit independent negative proposals for altered source, review, replay or environment, missing or duplicate AND slots, failed tactic presented as closure, expired fencing token and an omitted use audit. | Each invalid promotion is rejected with a recorded reason and unchanged journal head. All Lean-produced children remain required. Scores, similarity, timeouts and missing backends confer no verification. |
| Q2.3 | From separate verified fixtures withdraw either of two prerequisites through [the coordinator operation](../src/omegaclaw/service.py) with the expected revision. Include a transitive dependent and an unrelated verified claim. Repeat with a stale revision. | One accepted journal event marks the prerequisite stale and every verified dependent tainted. The other lemma and unrelated claim remain verified. Rebuilt status agrees after restart. A stale request commits nothing. Use an in-image trusted coordinator harness for this internal method. No public withdrawal endpoint is assumed. |

### Q3 · Phase 2 screening and evidence

| ID | Exercise | Pass condition |
|---|---|---|
| Q3.1 | Recreate P08 and P09 from the retained parent and candidate sources under equal allowed budgets, matching policy, imports and environment, without added premises. Include a syntactically different equivalent declaration. | A deployed `POST /formal-elaborate` returns a bound receipt with elapsed time. The receiver can reconstruct the equality decision. No matching candidate search, attempt or tactic charge occurs. Demonstrate at least one actual preflight, since a syntactic skip cannot prove endpoint coverage. |
| Q3.2 | Change the budget, ordered locals or premise prefix separately. Alter a saved receipt, then test an unavailable preflight. | Changed inputs cannot reuse the old equality decision. Eligible work can proceed under its own allowance. Corrupt evidence fails offline validation. Unavailable preflight cannot certify a duplicate or a proof. |
| Q3.3 | Obtain authorized P07 and P08 exports through the production SDK and PostgreSQL-backed receiver. Interrupt a part, alter a part and request one without a grant. | Record bounded storage reads of at most 4 MiB per part, with no whole-object fetch on the range path. Verify every part, final length, SHA-256 and export chain. A transient failure recovers within the client retry allowance. Corruption, missing grants and downloads over 128 MiB fail closed. Test through a legitimate export or fixture grant, leaving the upload limit intact. |
| Q3.4 | Run the [shared-assignment control](implementation-assessment-2026-12-13/shared_replay_control.py) with the standalone companion REPL. Check the public provider's handling of that trace. This diagnostic requires no deployed MCTS service. | Fresh Lean replay agrees on the proof term. Both slots survive. Slot 1 has a complete inspection after two steps, no holes and no invented tactic. Changed slot, boundary or hole fails validation. Public formal-v2 must withhold unsupported proof publication. Record this as diagnostic coverage only. |

Historical inputs are `.runs/putnam10-1109714-20261208T0523Z/<case>/proof-export.json`. They are local fixtures. Provision them separately on a clean host. Use [the historical comparison](implementation-assessment-2026-12-13/research_checks.py) to extract the controls. Historical matches alone do not establish deployed savings.

| Case | Bytes | SHA-256 of original export |
|---|---:|---|
| P07 | 19,250,123 | `40a95ec6940172fddcb5f8a52db6ee47a59aee9d56fd84863022bdf772ea829f` |
| P08 | 20,937,691 | `e5823e2c5b592a04bf636b9de601c945d0e0b5aa4d9fb2adad8cdc334f4989cd` |
| P09 | 15,175,418 | `871c987607529f36af1303ea253aa6ca95bb5530c69c3caf2b22163c6ff1c9c5` |

### Q4 · Phase 3 restart and accounting

Start a fresh case per fault. Capture the receiver operation and provider attempt **before** interruption. Signal only the selected service, verify container exit and restart it against the same volumes. A signal after settlement or before the required checkpoint is a missed injection. Repeat it under a new case ID and retain both records.

| ID | Fault and timing | Pass condition |
|---|---|---|
| Q4.1 | Kill Omega, then in a separate case kill the receiver, during an active native attempt. | The original task, input, deadline, request fingerprint, admitted operation reference, run and reservation survive. Observation reconnects, no duplicate work is launched and the final report reconciles with the journal. Include event history and the underlying exception on any `OBSERVATION_SUSPENDED`. |
| Q4.2 | Kill the provider with recovery disabled. | The interrupted attempt settles conservatively. No fabricated closure, replacement attempt, replenished budget or verification from interrupted evidence. A subsequent explicit retry obeys the remaining allowance and normal v2 initial-input semantics. |
| Q4.3 | Set `MATHS_AI_FROZEN_RECOVERY=1` on the **provider service** in the case override. Use a frozen source search. Kill after a persisted split with two open siblings and a nonempty queue, before a terminal result. | On the same host the original running attempt restores at least once. A fresh Lean session reconstructs the accepted prefix and the complete ordered child contexts. The next expansion follows the restored queue. Retain before and after digests, attempt identity, restoration and reconstruction counters, elapsed time and independent replay if solved. A clean restart from the root cannot pass this case. |
| Q4.4 | In isolated copies test a changed frontier digest, environment, profile or model, an expired deadline, a pending tactic and two competing owners. | No incompatible or expired continuation. At most one owner writes. Unknown native cost consumes the original reservation. A checkpoint awaiting verification requires independent reconciliation. No pending work counts as closure. |
| Q4.5 | Drop a completed replay response and recreate the receiver and provider. Separately simulate unavailable receipt lookup, then recovery. | Reconcile the same replay ID and request to one terminal receipt. Exactly one native replay. Unknown delivery retains the reservation and cannot promote or silently retry. No task can claim successful settlement while work is uncertain. |

For Q4.3 observe `/var/lib/atp/provider/formal/frozen-frontiers/` on the provider state volume. Use the [process control](implementation-assessment-2026-12-13/provider_restart_control.py) as the deterministic oracle. Its 16-step example charges three trial steps, one reconstruction step and three internal verification steps, leaving nine. A trained-model run can take a different path. It must reconcile its own counters and show actual continuation before the original deadline. Independent replay has its own allowance. The standard [restart watcher](../scripts/test-container-restart.sh) checks an active attempt and identity preservation. Q4.3 additionally requires a checkpoint-aware trigger and queue comparison.

### Q5 · Phase 4 research and reuse

Use the [v3 policy input](deployment-qualification/bounded-v3.json) with a 600-second task timeout as the proposed starting configuration. It allows 48 steps and 30 seconds per search, 64 steps and 15 seconds per independent replay, 240 cumulative search steps and 320 cumulative replay steps. Reserve one parent use audit of at most 30 seconds. The task deadline always applies. Record any different limits before running a case.

| ID | Exercise | Pass condition |
|---|---|---|
| Q5.1 | Repeat the [controlled two-round case](../src/omegaclaw/tests/test_research_rounds.py) inside the candidate runtime. Interrupt once between rounds. | Preserve the completed generation on resume. Observe an initial failed parent, a verified first lemma, a failed retry, a different obstruction, a verified second lemma and a verified final parent. Exactly two generation receipts, two candidate searches, three parent attempts and one successful use audit. Both lemma constants occur in the compiled parent proof. |
| Q5.2 | Offer a repeated statement, a plan missing remaining obligations, malformed second response, insufficient parent capacity and an early successful retry in separate controls. | Exclusions and stop reasons are reconstructible. No unbudgeted generation or duplicate call. A malformed response settles once. Early success ends after one generation. A plan is scheduling evidence only. |
| Q5.3 | Supply both lemmas but use only one. Attempt direct promotion without the successful audit. Modify a copy of the generation receipt. | The receiver withholds parent promotion, the gate rejects the bypass and the offline assessor rejects the altered evidence. The independent lemma proofs remain available. |
| Q5.4 | Run the live one-round release case on [real cancellation](../fixtures/proof_probe/real_cancel_nonzero.json). Run a separate predeclared v3 case with real intake, research, search and replay. | The first meets the existing release assessor. The second meets all Q5.1 mathematical conditions and shows actual provider calls, original responses, separate candidate and parent certificates, and two distinct obstruction contexts. Match [export assessment](../src/omegaclaw/deployed_refinement.py) and [evidence classification](../src/omegaclaw/evidence_report.py) to the authoritative head. |

Predeclare the live theorem, budget, allowed number of runs and expected result in the case record. A direct proof, one-round proof or valid exhaustion is a legitimate mathematical outcome. Record it accurately and mark the required two-round demonstration **not exercised**. Do not inject failed attempts or scripted proposals into live evidence. A controlled case cannot substitute for Q5.4.

## 4. Optional profiles and exclusions

- **MCTS.** Use a separate installation with [compose.mcts.yaml](../compose.mcts.yaml), `mcts-source-aware` / `puct` and reuse disabled. Pin the external model and companion REPL. Demonstrate a positive and an exhausted run, retained progress pages, closed-statement replay, and rejection of local-name, universe and fingerprint drift. Verify that source-prefix reuse is refused. MCTS tree recovery and MCTS lemma reuse are outside the candidate.
- **Neo4j.** The full Compose file has no Neo4j service. Where explicitly enabled, project a verified claim and a withdrawal, interrupt and rebuild the projection, then compare IDs, dependency edges, statuses and the projection watermark at the same journal revision. During lag the journal remains authoritative.
- **MORK, PLN and critic.** Native MORK build checks belong to Q1. Claim runtime use only with per-case invocation records, input and output hashes, implementation or rule versions, and a trace linking the result to scheduling. Record absent integrations as disabled. Reading prior critic records does not demonstrate a new critic invocation.

No claim covers multi-host takeover, automatic cross-proof invalidation, an improved benchmark score or rollout to a shared environment.

## 5. Execution guide

Run from a clean, pinned receiver checkout. Use the installed locked environment. For container runs, export a unique lowercase `RUN_ID` and a disposable `PERSISTENT_ATP_DB_PASSWORD`. Provision the assets or arrange access to the manifest sources. The first block is read-only with respect to the application. Its final assertion is **expected to fail at the assessed baseline**.

```bash
export PYTHONDONTWRITEBYTECODE=1 PYTHON_DOTENV_DISABLED=1
export PATH="$PWD/.venv/bin:$PATH"
export PYTHONPATH=src:packages/persistent-atp-client/src
.venv/bin/python -m omegaclaw.deployment_manifest \
  --manifest deploy/runtime-manifest.json --root . check --require-build-inputs
.venv/bin/python - <<'PY'
from omegaclaw.probe_inputs import read_json, task_request
policy = read_json("docs/deployment-qualification/bounded-v3.json")[1]
spec = read_json("fixtures/proof_probe/truth.json")[1]
task = task_request(spec, "reference", 600, policy=policy)
assert task["refinement_budget"] == policy
assert (task["refinement_policy"], task["max_cycles"], task["max_research"]) == ("bounded-v3", 3, 2)
PY
```

After packaging is reconciled, the following commands run the existing reference and installation gates. They create containers and build images. The reference script removes its own disposable volumes. Reproduction calls the native acceptance script and saves `reproduction.json`.

```bash
set -eu
: "${RUN_ID:?set a new case-safe run ID}"
: "${PERSISTENT_ATP_DB_PASSWORD:?use an isolated password}"
root="$PWD/.runs/deployment-qualification/$RUN_ID"
mkdir -p "$PWD/.runs/deployment-qualification"
mkdir "$root"
export PERSISTENT_ATP_PYTHON="$PWD/.venv/bin/python"
bash scripts/test-container-reference.sh "$root/reference"
.venv/bin/python -m omegaclaw.release_qualification reproduce --output "$root/host"
```

The [live release driver](../scripts/release-live-acceptance.sh) requires an authorized `DEEPSEEK_API_KEY` and a unique `PERSISTENT_ATP_RELEASE_RUN_ID`. After approving the live budget, run `bash scripts/release-live-acceptance.sh "$root/live"` for the existing refinement case, lost replay delivery and receiver/provider interruption. Schedule Omega interruption separately.

For the **additional** v3 case use a fresh project and a previously selected specification mounted at `/evidence/spec.json`. This example assumes the entry checks pass, the input path is in `V3_SPEC` and live credentials are exported. Both live drivers can incur model charges.

```bash
: "${V3_SPEC:?select a predeclared live theorem specification}"
: "${DEEPSEEK_API_KEY:?configure the approved live credential}"
export PERSISTENT_ATP_INTAKE_PROVIDER=DeepSeek PERSISTENT_ATP_OMEGA_PROVIDER=DeepSeek
export COMPOSE_PROJECT_NAME="atp-acceptance-v3-$RUN_ID"
export PERSISTENT_ATP_EVIDENCE="$root/v3"
mkdir "$PERSISTENT_ATP_EVIDENCE"
cp "$V3_SPEC" "$PERSISTENT_ATP_EVIDENCE/spec.json"
cp docs/deployment-qualification/bounded-v3.json "$PERSISTENT_ATP_EVIDENCE/policy.json"
bash scripts/test-container-case.sh "$PERSISTENT_ATP_EVIDENCE" \
  --spec /evidence/spec.json --policy /evidence/policy.json \
  --expect verified-refinement --timeout 600
```

After a successful client exit, check the original operations and export against the selected input. This extra check distinguishes a verified two-round result from early success. It cannot establish live model execution. Verify that separately against provider logs and the recorded responses.

```bash
.venv/bin/python - "$PERSISTENT_ATP_EVIDENCE" <<'PY'
import json
import sys
from pathlib import Path
from omegaclaw.deployed_refinement import assess_refinement_export

root = Path(sys.argv[1])
def read(name):
    return json.loads((root / name).read_bytes())

report = read("report.json")
frame = read("input.json")["persistent_atp_task"]
policy, spec = read("policy.json"), read("spec.json")
if report["passed"] is not True:
    raise SystemExit("Client acceptance failed")
if (frame["refinement_policy"] != "bounded-v3" or policy["version"] != 3
        or frame["refinement_budget"] != policy or frame["spec"] != spec
        or (frame["max_cycles"], frame["max_research"]) != (3, 2)):
    raise SystemExit("Task and selected v3 inputs differ")
final = report["final"]
result = assess_refinement_export(
    (root / "proof-export.json").read_bytes(), final, policy,
    literal_target=spec["theorem"], operations=read("operations.json"))
if (final["cycles_used"], final["research_used"]) != (3, 2):
    raise SystemExit("Two-round path not exercised")
if len(result["research_receipts"]) != 2 or len(result["candidates"]) != 2:
    raise SystemExit("Expected two generations and two verified candidates")
claims = [*result["candidates"], result["parent"]]
if len({row["certificate_id"] for row in claims}) != 3:
    raise SystemExit("Expected three distinct certificates")
print("Two-round evidence checked")
PY
```

The case driver leaves services running. On both success and failure, collect evidence and stop only this project with the same Compose files. Preserve its volumes for inspection.

```bash
docker compose -p "$COMPOSE_PROJECT_NAME" -f compose.full.yaml \
  -f "$PERSISTENT_ATP_EVIDENCE/case.override.json" --profile live-acceptance down
```

These drivers provide partial coverage. Q2 fault injection and withdrawal, Q3 production range instrumentation and Q4 checkpoint-triggered interruption require dedicated controls. Do not infer their success from the shell exit status.

## 6. Evidence and decision rule

Keep an index under `.runs/deployment-qualification/<run-id>/`. Each row contains the check ID, profile, live or controlled mode, input hash, expected result, observed result, UTC timestamps, verdict, reason and relative paths with SHA-256 hashes. Preserve failed attempts and reruns separately.

| Evidence | Minimum contents |
|---|---|
| Installation | Receiver and provider commits, effective provider file hashes, ordered patches, manifest hash, image inventories and IDs, sanitized configuration, host fingerprint, toolchain, model and tokenizer digests, cache state, build time and resource measurements. |
| Managed task | `input.json`, `events.json`, `frames.json`, full `operations.json`, `report.json`, `proof-export.json`, client exit status, service logs and provider run observations. Include original task, request, operation, proof, claim, declaration, run, attempt, certificate and replay IDs where applicable. |
| Faults and costs | Pre-fault checkpoint and budget, signal timestamp, service identity before and after, post-recovery observations, worker and replay counts, terminal costs, original deadlines, missing evidence and any remaining reconciliation. |

For every settled task compare the literal theorem, proof ID, terminal claim status, revision and journal hash across Omega, receiver and checked export. Verify the full hash chain and referenced artifact bytes. Reconcile the phase charges with original provider records. Require `execution_settled=true` for an ordinary terminal pass. A deliberate uncertainty test must demonstrate its documented refusal and retained reservation, then reconcile or quarantine its isolated project.

- **PASS** requires all stated evidence for the check. **FAIL** means an observed violation. **BLOCKED** identifies a missing prerequisite. **NOT EXERCISED** covers a missed trigger, skipped required check or a run that took another path. **OUT OF SCOPE** applies only to explicitly excluded optional profiles.
- **Local paired deployment qualified** requires Q0–Q5 to pass on the declared candidate, with no unresolved test operations or unexplained identity or budget discrepancies. Record controlled and live results separately. A partial pass may describe individual verified capabilities only.
- **Release qualified** additionally requires matching installation reports from two distinct supported hosts, successful core and release CI for the same commit with `include_live=true`, retained native and live evidence, and a passing [release assessment](../src/omegaclaw/release_qualification.py). Follow the [collection instructions](../deploy/README.md#remaining-task-acceptance-and-release-evidence). Attach the phase-specific results alongside the existing assessment.
- **Stop and investigate** any false verification, lost child, unauthorized write, duplicate execution or budget reset. Preserve evidence and isolate the project. For a repeat, use the last known good image IDs and compatible state in a separate project. Never rewrite the journal to make a check pass.

See the [implementation log](atp-remediation-log.md) for the local tests already performed and the intermittent v1 observation suspension that Q4.1 should investigate.
