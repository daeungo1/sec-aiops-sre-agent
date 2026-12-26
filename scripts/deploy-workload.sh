#!/usr/bin/env bash
# Deploys the synthetic workload (AKS, MySQL, Log Analytics, alert) into one resource group.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${SUBSCRIPTION_ID:?}" "${RESOURCE_GROUP:?}" "${LOCATION:=koreacentral}"
AZ=(az --only-show-errors)
"${AZ[@]}" group create --subscription "$SUBSCRIPTION_ID" -n "$RESOURCE_GROUP" -l "$LOCATION" --tags purpose=aiops-sre-agent-test -o none
# The password is generated, used once and never stored. Reset it with "az mysql flexible-server update" if needed.
params=$(mktemp); trap 'rm -f "$params"' EXIT; chmod 600 "$params"
python3 - "$@" > "$params" <<'PY'
import json, secrets, sys
values = {"mysqlPassword": "Aa1!" + secrets.token_urlsafe(24)}
for arg in sys.argv[1:]:
    key, value = arg.split("=", 1)
    values[key] = {"true": True, "false": False}.get(value, value)
print(json.dumps({"$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#",
                  "contentVersion": "1.0.0.0", "parameters": {k: {"value": v} for k, v in values.items()}}))
PY
"${AZ[@]}" deployment group create --subscription "$SUBSCRIPTION_ID" -g "$RESOURCE_GROUP" -n aiops-workload \
  -f infra/main.bicep -p "@$params" --query properties.outputs -o json
