#!/usr/bin/env bash
# Required live refinement plus Omega, receiver, provider and receipt recovery.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
evidence=${1:?usage: release-live-acceptance.sh NEW_EVIDENCE_DIRECTORY}
mkdir -p "$evidence"
evidence=$(cd "$evidence" && pwd)
: "${PERSISTENT_ATP_RELEASE_RUN_ID:?set a unique release run identity}"
: "${DEEPSEEK_API_KEY:?live acceptance requires configured model credentials}"
: "${PERSISTENT_ATP_V3_CASE:?select a predeclared fixture for the two-round check}"
[[ "$PERSISTENT_ATP_V3_CASE" =~ ^[a-z0-9][a-z0-9_-]*$ ]] || exit 2
v3="$evidence/two-round"
mkdir "$v3"
printf '%s\n' "$PERSISTENT_ATP_V3_CASE" > "$v3/case.txt"
cp "fixtures/proof_probe/$PERSISTENT_ATP_V3_CASE.json" "$v3/spec.json"
cp docs/deployment-qualification/bounded-v3.json "$v3/policy.json"
"${PERSISTENT_ATP_PYTHON:-python}" scripts/check-acceptance-policies.py "$v3/spec.json" "$v3/policy.json"
export PERSISTENT_ATP_INTAKE_PROVIDER=DeepSeek
export PERSISTENT_ATP_OMEGA_PROVIDER=DeepSeek
export COMPOSE_PROJECT_NAME="atp-acceptance-release-live-${PERSISTENT_ATP_RELEASE_RUN_ID}"
active_stage=''
stop_case() {
  local stage=$1 project override log_status=0
  case "$stage" in
    replay) project="atp-acceptance-replay-${PERSISTENT_ATP_RELEASE_RUN_ID}"; override="$evidence/replay/fault.override.json" ;;
    *) project="atp-acceptance-release-${stage}-${PERSISTENT_ATP_RELEASE_RUN_ID}"; override="$evidence/$stage/case.override.json" ;;
  esac
  if [[ -f "$override" ]]; then
    COMPOSE_PROJECT_NAME="$project" docker compose -f compose.full.yaml -f "$override" \
      --profile live-acceptance logs --no-color > "$evidence/$stage/final-compose.log" 2>&1 || log_status=$?
    # A failed stop must fail this release before another case can claim 8765.
    COMPOSE_PROJECT_NAME="$project" docker compose -f compose.full.yaml -f "$override" \
      --profile live-acceptance down > "$evidence/$stage/cleanup.log" 2>&1 || return $?
  fi
  active_stage=''
  return "$log_status"
}
cleanup() {
  if [[ -n "$active_stage" ]]; then stop_case "$active_stage" || true; fi
}
trap cleanup EXIT
active_stage=refinement
COMPOSE_PROJECT_NAME="atp-acceptance-release-refinement-${PERSISTENT_ATP_RELEASE_RUN_ID}" \
  bash scripts/test-container-case.sh "$evidence/refinement" \
    --spec /cases/real_cancel_nonzero.json --expect verified-refinement --timeout 1200
stop_case refinement
active_stage=two-round
COMPOSE_PROJECT_NAME="atp-acceptance-release-two-round-${PERSISTENT_ATP_RELEASE_RUN_ID}" \
  bash scripts/test-container-case.sh "$v3" --spec /evidence/spec.json --policy /evidence/policy.json \
    --expect verified-refinement --timeout 600
stop_case two-round
"${PERSISTENT_ATP_PYTHON:-python}" -m omegaclaw.two_round_qualification "$v3"
active_stage=replay
COMPOSE_PROJECT_NAME="atp-acceptance-replay-${PERSISTENT_ATP_RELEASE_RUN_ID}" \
  PERSISTENT_ATP_REPLAY_RECOVERY=1 bash scripts/test-container-replay-delivery.sh "$evidence/replay"
stop_case replay
for target in omega receiver provider; do
  active_stage=$target
  mkdir -p "$evidence/$target"
  # The larger initial search supplies a measurable interruption window.
  python - "$evidence/$target/case.override.json" <<'PY'
import json,sys
from pathlib import Path
Path(sys.argv[1]).write_text(json.dumps({'services':{'acceptance':{'command':[
 '--trusted-http-host','receiver','--spec','/cases/logarithm.json','--expect','operational','--timeout','900']}}}))
PY
  COMPOSE_PROJECT_NAME="atp-acceptance-release-${target}-${PERSISTENT_ATP_RELEASE_RUN_ID}" \
    bash scripts/test-container-restart.sh "$target" "$evidence/$target"
  stop_case "$target"
done
