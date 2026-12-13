#!/usr/bin/env bash
# Start and interrupt one isolated full-acceptance project; preserve evidence.
set -euo pipefail
target=${1:?usage: test-container-restart.sh omega|receiver|provider|frontier EVIDENCE_DIRECTORY [COMPOSE_OPTIONS...]}
evidence=${2:?provide a new acceptance evidence directory}
shift 2
: "${COMPOSE_PROJECT_NAME:?set a dedicated atp-acceptance-* Compose project}"
case "$COMPOSE_PROJECT_NAME" in atp-acceptance-*) ;; *) exit 2 ;; esac
service=$target
observe=(observe)
case "$target" in
  frontier) service=provider; observe+=(--frontiers) ;;
  omega|receiver|provider) ;;
  *) exit 2 ;;
esac
cd "$(dirname "${BASH_SOURCE[0]}")/.."
mkdir -p "$evidence"
evidence=$(cd "$evidence" && pwd)
test ! -e "$evidence/report.json"
test ! -e "$evidence/provider-before-restart.json"
export PERSISTENT_ATP_EVIDENCE="$evidence"
compose=(docker compose "$@" -f compose.full.yaml -f "$evidence/case.override.json" --profile live-acceptance)
# Attach the watcher while startup is still running. All observation and kill
# commands run in this process so an interactive tool boundary cannot miss the
# short native attempt between its observation and the signal.
"${compose[@]}" up -d > "$evidence/startup.log" 2>&1 &
startup_pid=$!
cleanup() {
  if [[ -n "$startup_pid" ]]; then kill "$startup_pid" 2>/dev/null || true; fi
  "${compose[@]}" logs --no-color > "$evidence/compose.log" 2>&1 || true
}
trap cleanup EXIT
deadline=$((SECONDS + 900))
while (( SECONDS < deadline )); do
  if [[ -n "$startup_pid" ]] && ! kill -0 "$startup_pid" 2>/dev/null; then
    wait "$startup_pid"
    startup_pid=''
  fi
  if "${compose[@]}" exec -T provider python /opt/atp/provider-runtime.py "${observe[@]}" > "$evidence/provider-current.json" 2>/dev/null && \
    docker run --rm --entrypoint python -v "$evidence:/evidence:ro" persistent-atp/acceptance:local -c \
    'import json, sys
from omegaclaw.frontier_qualification import interrupted_split
d=json.load(open("/evidence/provider-current.json"))
if sys.argv[1]=="frontier": raise SystemExit(interrupted_split(d) is None)
raise SystemExit(not any(a["started_at"] is not None and a["ended_at"] is None for a in d["attempts"]))' "$target"; then
    cp "$evidence/provider-current.json" "$evidence/provider-before-restart.json"
    "${compose[@]}" exec -T omega cat /PeTTa/repos/Omega/memory/persistent_atp/workflow.json > "$evidence/omega-before-restart.json"
    signal_at=$(date +%s.%N)
    printf '{"target":"%s","at":%s}\n' "$target" "$signal_at" > "$evidence/restart-signal.json"
    "${compose[@]}" kill -s SIGKILL "$service"
    if [[ "$target" == frontier ]]; then
      # Read the stopped volume before recovery can replace the checkpoint.
      "${compose[@]}" run --rm --no-deps -T provider "${observe[@]}" > "$evidence/provider-stopped.json"
    fi
    "${compose[@]}" up -d --no-deps "$service"
    break
  fi
  if [[ -e "$evidence/report.json" ]]; then
    echo 'Client finished without an observed interruption; this case did not pass.' >&2
    exit 1
  fi
  sleep 1
done
test -e "$evidence/restart-signal.json"
if [[ -n "$startup_pid" ]]; then wait "$startup_pid"; startup_pid=''; fi
# Compose versions may omit already-exited containers from `wait`; inspect the
# original client's actual exit state as well as its authoritative report.
"${compose[@]}" wait acceptance || true
"${compose[@]}" ps -a --format json acceptance > "$evidence/client-container.json"
"${compose[@]}" exec -T provider python /opt/atp/provider-runtime.py "${observe[@]}" > "$evidence/provider-after-restart.json"
"${compose[@]}" exec -T omega cat /PeTTa/repos/Omega/memory/persistent_atp/workflow.json > "$evidence/omega-after-restart.json"
"${compose[@]}" logs --no-color > "$evidence/compose.log"
docker run --rm --entrypoint python -v "$evidence:/evidence:ro" persistent-atp/acceptance:local -c '
import json
from pathlib import Path
from omegaclaw.restart_evidence import assess
root=Path("/evidence")
read=lambda name:json.loads((root/name).read_text())
container=read("client-container.json")
if isinstance(container,list):
 assert len(container)==1
 container=container[0]
assert container["State"]=="exited" and container["ExitCode"]==0,container
assert read("report.json")["passed"] is True
result=assess(read("provider-before-restart.json"),read("provider-after-restart.json"),signal_at=read("restart-signal.json")["at"])
if read("restart-signal.json")["target"]=="frontier":
 from omegaclaw.frontier_qualification import assess_frontier
 continued=assess_frontier(read("provider-stopped.json"),read("provider-after-restart.json"),signal_at=read("restart-signal.json")["at"])
 if continued["original_run_ids"]!=result["original_run_ids"]: raise ValueError("restart trigger changed runs")
 result=continued
old=read("omega-before-restart.json");new=read("omega-after-restart.json")
assert old["tasks"] and set(old["tasks"])==set(new["tasks"])
for key,task in old["tasks"].items():
 for field in ("request","created_at","deadline","proof_id"):
  assert task.get(field)==new["tasks"][key].get(field),field
for key,intent in old.get("intents",{}).items():
 current=new["intents"][key]
 for field in ("id","kind","request","fingerprint"):
  assert intent.get(field)==current.get(field),field
 if intent.get("ref") is not None:assert intent["ref"]==current.get("ref")
result.update(task_identity_preserved=True,original_operation_refs_preserved=True,target=read("restart-signal.json")["target"])
print(json.dumps(result,sort_keys=True))' > "$evidence/restart-check.json"
