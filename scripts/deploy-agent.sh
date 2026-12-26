#!/usr/bin/env bash
# Renders agent/ and deploys it with the official microsoft/sre-agent templates.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${SUBSCRIPTION_ID:?}" "${RESOURCE_GROUP:?}" "${LOCATION:=koreacentral}" "${SRE_TEMPLATES:?path to microsoft/sre-agent/sreagent-templates}"
export LOCATION
WORKSPACE_ID=$(az deployment group show --subscription "$SUBSCRIPTION_ID" -g "$RESOURCE_GROUP" -n aiops-workload --query properties.outputs.workspaceId.value -o tsv)
export WORKSPACE_ID
rm -rf build/agent && mkdir -p build && cp -r agent build/agent
python3 - <<'PY'
import os, re
for name in ("agent.json", "connectors.json"):
    path = f"build/agent/{name}"
    text = open(path, encoding="utf-8").read()
    open(path, "w", encoding="utf-8").write(re.sub(r"\$\{(\w+)\}", lambda m: os.environ[m[1]], text))
PY
"$SRE_TEMPLATES/bin/deploy.sh" build/agent "$@"
