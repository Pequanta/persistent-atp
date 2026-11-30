#!/usr/bin/env bash
# Build the receiver roles used by compose.full.yaml from one committed source tree.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
output=${1:?usage: pin-receiver-build.sh NEW_PIN_ENV [GIT_REVISION]}
revision=$(git rev-parse --verify --end-of-options "${2:-HEAD}^{commit}")
if [[ -e "$output" ]]; then
  echo "Pin already exists: $output" >&2
  exit 1
fi
mkdir -p "$(dirname "$output")"
work=$(mktemp -d "$(dirname "$output")/.receiver-build.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/source"
git archive "$revision" | tar -x -C "$work/source"
source_dir=$(cd "$work/source" && pwd)

for target in reference production; do
  image=receiver
  if [[ "$target" == production ]]; then image=receiver-production; fi
  docker build -f "$source_dir/deploy/receiver.Dockerfile" --target "$target" \
    --label "org.opencontainers.image.revision=$revision" --iidfile "$work/$target.id" \
    -t "persistent-atp/$image:git-$revision" "$source_dir"
  image_id=$(cat "$work/$target.id")
  [[ "$image_id" =~ ^sha256:[0-9a-f]{64}$ ]]
  # Check the build inventory and the installed files used by the live receiver.
  docker run --rm -i --read-only --network none --user "$(id -u):$(id -g)" --entrypoint python \
    --mount "type=bind,source=$source_dir,target=/source,readonly" "$image_id" -I - > "$work/$target.source" <<'PY'
from importlib.util import find_spec
import json
from pathlib import Path
from mathproof.schemas import SCHEMAS_DIR
from omegaclaw.deployment_manifest import sha256, source_identity

source = source_identity("/source")
if json.loads(Path("/opt/atp/runtime-source.json").read_bytes()) != source:
    raise SystemExit("Embedded source inventory differs from the requested Git revision")
expected_schemas = {p.name: sha256(p) for p in Path("/source/schemas").glob("*.schema.json")}
if not expected_schemas or {p.name: sha256(p) for p in SCHEMAS_DIR.glob("*.schema.json")} != expected_schemas:
    raise SystemExit("Installed schemas differ from the requested Git revision")
for module in ("mathproof.search_observations", "mathproof.maths_ai_http", "omegaclaw.formal_runtime",
               "omegaclaw.receiver", "mork.backend.view"):
    relative = module.replace(".", "/") + ".py"
    key = relative if module.startswith("mork.") else "src/" + relative
    if sha256(find_spec(module).origin) != source["files"][key]:
        raise SystemExit(f"Installed module differs from the requested Git revision: {module}")
print(source["sha256"])
PY
done
cmp "$work/reference.source" "$work/production.source"
{
  echo "# Git revision $revision"
  echo "# Source inventory SHA-256 $(cat "$work/reference.source")"
  echo "PERSISTENT_ATP_REFERENCE_IMAGE=$(cat "$work/reference.id")"
  echo "PERSISTENT_ATP_PRODUCTION_IMAGE=$(cat "$work/production.id")"
} > "$work/pin.env"
# Publish the pin only after both builds and checks succeed. Keep earlier evidence.
ln "$work/pin.env" "$output"
cat "$output"
