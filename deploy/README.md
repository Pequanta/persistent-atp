# Container deployment

Host prerequisites are Git, Docker with BuildKit and Docker Compose. The full
CPU profile requires Linux x86-64 with AES/SSE2. The reference profile runs
without the native/model stack. No host Python, Rust, Lean, Neo4j or LangGraph
installation is required.

## Reference profile

From the repository root:

```bash
docker compose --profile reference build reference-init
docker compose --profile reference up -d --wait receiver-reference
curl --fail http://127.0.0.1:8765/ready
docker compose --profile reference stop
```

`/health` is process liveness. `/ready` checks the selected storage and provider
configuration in background workers. A listening process is not yet ready.
Readiness never establishes mathematical verification.

`bash scripts/test-container-reference.sh` creates and removes an isolated test
project, including its test volumes. It collects evidence in
`.runs/container-reference`. Ordinary `docker compose down` retains application
volumes. Use a separate Compose project for experiments.

The initializer creates the token and configuration once. Repeated startup
validates the existing bytes. A changed supplied token, profile, or native
binding fails instead of changing pending requests' interpretation.

## Full CPU build and startup

The manifest pins Python base images, PostgreSQL, Omega/PeTTa, Lean, Mathlib,
Pantograph, MORK, Rust, the provider source/patch, and model/tokenizer assets.
The native build runs Rust tests and requires 97 native Python tests with no
skips. Build logs are necessary evidence; file presence is not a passing gate.

```bash
bash scripts/build-containers.sh
```

This downloads and builds substantial native/model dependencies. Application
images retain Git, elan/lake and native Git metadata because runtime environment
validation uses them. Receiver and provider use separate Python environments.
Each application image and the native-assets image records the same build and release input scope at `/opt/atp/runtime-source.json`, including scripts, workflows and formal fixtures. The Docker context includes that scope. Release acceptance inspects all six image IDs, extracts each image inventory and compares every file hash with the checkout before running native tests. A missing inventory or stale image fails qualification; a matching tag alone is insufficient.

Set `PERSISTENT_ATP_DB_PASSWORD` in your environment or private root `.env`.
The database receives it through libpq environment settings, so URI escaping is
unnecessary. Set `PERSISTENT_ATP_INTAKE_PROVIDER=DeepSeek` or `ASIOne` and the
corresponding API key to enable informal intake/research. Empty leaves live
intake disabled. Credentials are supplied at runtime and excluded from image
contexts. `HF_TOKEN` is optional for the currently public pinned model release.

```bash
docker compose -f compose.full.yaml up -d --wait --wait-timeout 900 receiver
```

Startup proceeds through installation/model initialization, PostgreSQL schema,
provider readiness, immutable environment binding and receiver readiness.
Only the receiver is published, on host loopback. Model and native inputs are
read-only in application containers. PostgreSQL, provider runs, receiver journals,
installation bindings and Omega memory have separate named volumes.

For native provider acceptance, mount an evidence directory writable by UID
10001 and the deployment's `model-assets` volume into the provider image, then
run its `native-test` command. It requires every test in the constructor,
constructed-search and frozen-native scopes to execute without skips and writes
`/evidence/native-provider-coverage.json`. It checks quantified goals, malformed
commands, independent replay and negative controls. This gate must pass before
claiming native readiness for release.

## Live deployed task

After the native gate passes, enable intake credentials and run:

```bash
docker compose -f compose.full.yaml --profile live-acceptance up -d
docker compose -f compose.full.yaml wait acceptance
```

The acceptance client hosts the WebSocket endpoint; Omega connects to it. The
default input is the implication specification in `fixtures/proof_probe`.
Override the client's `--spec`, `--policy`, `--expect` and `--expect-reason` for
other cases. Expected outcomes and budgets are operator test settings, separate
from the literal theorem specification.

The client sends one managed task, checks the final report against receiver
authority, requires settled execution, collects the real SDK export and verifies
its hash chain/artifacts. Evidence is written under `.runs/full-acceptance`.
The client runs in a container and does not have the Docker socket.

For an external WebSocket endpoint, use profile `omega` and set `OMEGA_WS_URL`.
The selected Omega provider/model can be set with
`PERSISTENT_ATP_OMEGA_PROVIDER` and `PERSISTENT_ATP_OMEGA_MODEL`.

## Acceptance checks and limits

Reference acceptance does not cover the full CPU deployment. Release acceptance
must also demonstrate a positive native proof, verified lemma reuse, bounded
exhaustion, and separate Omega/receiver/provider restart cases. Restart evidence
must retain original task/request/run identities and budgets. Uncertain replay
delivery must be reconciled against its original receipt; restarting a container
does not authorize replacement mathematical work.

Use a fresh `COMPOSE_PROJECT_NAME=atp-acceptance-...` and evidence directory for
each independent case. The shell drivers require the same database/intake
settings as Compose. Root `.env` supplies runtime credentials to Compose;
credentials do not belong in case files or committed evidence.

```bash
export COMPOSE_PROJECT_NAME=atp-acceptance-conjunction
bash scripts/test-container-case.sh .runs/conjunction --spec /cases/conjunction.json
```

`scripts/test-container-case.sh` forwards the remaining arguments to the task
client. For a restart case, prepare a new evidence directory containing its
`case.override.json` and any referenced policy/spec files, then run:

```bash
export COMPOSE_PROJECT_NAME=atp-acceptance-restart-omega
bash scripts/test-container-restart.sh omega .runs/restart-omega
```

That driver starts the stack with its watcher already attached, kills the
selected service during an observed native attempt, and checks both the final
client report and original task/operation/run/budget identities. Use separate
projects for `receiver` and `provider`. The provider interruption case must
configure the client to expect an unverified outcome; frontier restoration is
not available. A case that misses the active attempt fails.

`scripts/test-container-mathlib-reuse.sh EVIDENCE_DIRECTORY` runs five required
controlled Mathlib tests against the provisioned native assets and binding. It
uses controlled candidates/tactics and actual Lean verification, rather than
claiming live invention. `scripts/test-container-replay-delivery.sh` injects a
lost verified replay reply in its own `atp-acceptance-replay-*` project and
requires the original operation to recover its receipt and settle after receiver/provider recreation, with exactly one native replay. Temporary receipt lookup failures remain running and resume automatically within the original deadline and lease; expired authority or unknown execution stays unresolved. A provider refusal before native dispatch may retry only the same bound replay identity and allowance.

After collection, `docker compose -f compose.full.yaml down` stops that selected
project while retaining its volumes. Use the same Compose override files when
collecting logs or stopping a case. `PERSISTENT_ATP_TEST_MODEL_VOLUME` can name
an existing verified model volume for test reuse; its contents are validated
again, never trusted from a marker alone.

Local acceptance was exercised on Linux x86-64 with AES/SSE2, Docker Compose
5.0.1, and a host with 15.24 GiB RAM. One observed loaded provider used about
2.3 GiB; that sample is not a peak-memory guarantee or a minimum host spec.
Native builds and model downloads require substantially more disk and time
than the reference profile. Reusing verified caches is supported; an empty-cache
build and a cached reproduction are different evidence.

Native frontier restoration and ThreadKeeper dispatch are outside this runtime's
current contracts. The unpublished advanced MORK fork is excluded. No image
publication or remote push is performed by these scripts.

## Remaining-task acceptance and release evidence

Release scripts run from the installed checkout; `PERSISTENT_ATP_PYTHON` can select its Python interpreter. The workflow uses the locked uv environment.

The manually dispatched `release-acceptance` workflow uses a provisioned
`persistent-atp-native` runner. It requires native/reuse execution counts and
runs a separate PostgreSQL job. Select `include_live` to require live refinement
and deployed crash recovery. Each live case collects logs and stops its Compose project before the next case starts, releasing the default receiver port. A stop failure prevents subsequent cases. A run without live checks records `not-requested`
and does not qualify a release. Configure the acceptance database password,
private source access and model credentials on that runner; the scripts retain
failure logs and source identities under `.runs/release`.

From an installed checkout, run the benchmark cases with:

```bash
python -m omegaclaw.coverage_probe --output .runs/coverage-NEW
```

Every case gets its own deployment identity, report and logs. Acceptance refreshes the full receiver operation snapshots after the terminal coordinator reply. It binds the compact `cycle` summary to the original public operation reference, complete bounded outcome and committed export, including initial-search details omitted from the reply. `operational`
expectations permit an unverified mathematical outcome; `verified-refinement`
requires candidate and parent replay, research lineage and actual-use evidence.
Each case mounts an immutable copy of the exact input specification and validates the exported parent against it. Missing, malformed or mismatched evidence fails the case. Stage diagnoses select the latest parent declaration first, then its latest search if present, with candidate claims and earlier attempts retained separately. The runner never converts installation failures into mathematical failures.

On each supported machine, use a clean checkout of the same commit:

```bash
python -m omegaclaw.release_qualification reproduce --output .runs/reproduction-NEW
python -m omegaclaw.release_qualification collect-ci --repository OWNER/REPO --run-id CORE_RUN --output .runs/core-ci.json
python -m omegaclaw.release_qualification collect-ci --repository OWNER/REPO --run-id RELEASE_RUN --output .runs/release-ci.json
python -m omegaclaw.release_qualification assess --baseline BASELINE.json --reproduction OTHER_MACHINE.json --core-ci .runs/core-ci.json --release-ci .runs/release-ci.json --output .runs/qualification.json
```

Collection uses authenticated, read-only GitHub API requests through `gh`.
Assessment requires passing remote jobs for the same commit, retained live-pass
and source evidence, matching input hashes and inventories extracted from immutable built image IDs on each host, measured installation costs and
separate host fingerprints. Installation reports distinguish launcher resource
measurements from container memory snapshots. Native build evidence records
whether Mathlib used its pinned binary cache or fell back to a source build.
Docker cache reuse is permitted and recorded; these commands do not claim a
cold build. No image publication is performed by these checks.

Existing intake, bounded and parent-refinement checkpoints using the previous configuration hash can resume only when every original setting still matches. They retain the original one-review limit, deadline and saved identities; an uncertain old model call is not repeated automatically. New operations use the configured review limit.

### External MCTS formal provider

For a trace that others can reproduce on this Docker host, build both receiver
images from a Git revision and save the resulting pin alongside the trace.
This uses the installed native-assets image. The build checks the source
inventory, installed schemas, and receiver modules before publishing the two
immutable local image IDs. It leaves the usual `:local` tags available.

```bash
bash scripts/pin-receiver-build.sh .runs/mcts-baseline/receiver.env HEAD
docker compose --env-file .env --env-file .runs/mcts-baseline/receiver.env \
  -p atp-mcts -f compose.full.yaml -f compose.mcts.yaml up --pull never -d --wait receiver
```

The same pin works with the bundled GNN configuration by omitting
`-f compose.mcts.yaml`. Keep the pin with the provider's formal binding and
the proof export. On another Docker host, rebuild from the recorded Git
revision or transfer the pinned images. Use the packaged receiver code and
schemas for this comparison.

The base Compose file uses the bundled `constructed` deployment and
`constructed-best-first-v1` profile. For an already running formal-v2 MCTS
provider published on host port 8000, use receiver images built from this checkout
and a fresh Compose project. When the native-assets image is already installed,
the MCTS path needs the reference and production receiver images:

```bash
docker compose --profile reference build reference-init
docker build -f deploy/receiver.Dockerfile --target production -t persistent-atp/receiver-production:local .
```

Configure the usual intake provider and credentials for informal theorem requests,
then start the receiver:

```bash
docker compose -p atp-mcts -f compose.full.yaml -f compose.mcts.yaml up -d --wait receiver
```

The overlay selects `mcts-source-aware` / `puct`, skips the bundled GNN
provider and asset download, and disables verified lemma reuse. Binding
initialization and the receiver use the same `PERSISTENT_ATP_FORMAL_URL`,
`PERSISTENT_ATP_FORMAL_DEPLOYMENT`, and `PERSISTENT_ATP_FORMAL_PROFILE`.
Unset old overrides before switching. A host receiver can use
`http://127.0.0.1:8000`.

For a provider that publishes its host port on loopback, use the shared-network
overlay. Set the name of the provider's existing Docker bridge and its DNS alias.
The upstream service must set `MATHS_AI_FORMAL_DEPLOYMENTS` to its mounted MCTS
registry. Both receiver and binding-init join the external bridge and keep their
project network for internal services.

```bash
export PERSISTENT_ATP_FORMAL_NETWORK=mathematics-ai-atp_maths_ai_network
export PERSISTENT_ATP_FORMAL_URL=http://api:8000
compose=(docker compose -p atp-mcts -f compose.full.yaml -f compose.mcts.yaml -f compose.mcts-network.yaml)
"${compose[@]}" up -d --wait receiver
```

To check the pre-existing installation pin from inside the receiver container,
run the two-step managed search with controlled intake and the real provider:

```bash
"${compose[@]}" run --no-deps --rm -T --entrypoint python \
  -v "$PWD/src/omegaclaw/tests/test_dual_formal_search.py:/tmp/managed_search.py:ro" \
  -e ATP_TEST_MCTS_URL="$PERSISTENT_ATP_FORMAL_URL" \
  -e ATP_TEST_FORMAL_BINDING=/installation/formal-binding.json \
  receiver /tmp/managed_search.py ManagedExhaustion.test_mcts -v
```

MCTS preflight compares the canonical `model.tactic_model_artifact` with
`GET /ready` runtime provenance before binding and again before dispatch.
The managed request asserts the checked digest. New exports retain it as
`runtime_checkpoint_sha256`. Historical exports can be read offline without
contacting the provider. The provider remains responsible for worker changes
after preflight.

Initialization persists the advertised backend, environment hash, model and
profile configuration in `formal-binding.json`. A changed pin requires a fresh
installation. GNN reuse retains its native environment validation. MCTS search
and obstruction research are available with reuse disabled. Qualified providers
also supply sampled Lean trials and a content-addressed environment manifest.
Research packets record provider sampling and receiver truncation separately.
Exports retain the environment evidence for offline checks. Older providers
can supply aggregate counters alone. Set `ATP_TEST_MCTS_REQUIRE_EVIDENCE=1`
in the acceptance process to require both trial observations and retrievable
environment evidence when qualifying a patched provider.

To exercise the managed exhaustion gate against two running providers:

```bash
ATP_TEST_GNN_URL=http://127.0.0.1:18081 ATP_TEST_MCTS_URL=http://127.0.0.1:8000 \
  ATP_TEST_FORMAL_EVIDENCE=.runs/dual-formal-acceptance \
  .venv/bin/python -m pytest -q src/omegaclaw/tests/test_dual_formal_search.py
```
