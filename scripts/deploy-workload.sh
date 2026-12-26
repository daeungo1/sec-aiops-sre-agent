#!/usr/bin/env bash
# Deploys the synthetic workload into one resource group: Azure resources (Bicep) and the shop app (AKS).
# Usage: SUBSCRIPTION_ID=... RESOURCE_GROUP=... scripts/deploy-workload.sh [bicepParam=value ...]
# KUBECTL can point to another kubectl command that is already signed in to the cluster.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${SUBSCRIPTION_ID:?}" "${RESOURCE_GROUP:?}" "${LOCATION:=koreacentral}" "${PYTHON:=python3}"
export AZURE_CORE_ONLY_SHOW_ERRORS=true
if [[ -z "${SKIP_INFRA:-}" ]]; then
  az group create --subscription "$SUBSCRIPTION_ID" -n "$RESOURCE_GROUP" -l "$LOCATION" --tags purpose=aiops-sre-agent-test -o none
  # The password is generated, used once and never stored. Reset it with "az mysql flexible-server update" if needed.
  mkdir -p build; params=build/params.local.json; trap 'rm -f "$params"' EXIT
  (umask 077; "$PYTHON" - "$@" > "$params") <<'PY'
import json, secrets, sys
values = {"mysqlPassword": "Aa1!" + secrets.token_urlsafe(24)}
for arg in sys.argv[1:]:
    key, value = arg.split("=", 1)
    values[key] = {"true": True, "false": False}.get(value, int(value) if value.isdigit() else value)
print(json.dumps({"$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#",
                  "contentVersion": "1.0.0.0", "parameters": {k: {"value": v} for k, v in values.items()}}))
PY
  az deployment group create --subscription "$SUBSCRIPTION_ID" -g "$RESOURCE_GROUP" -n aiops-workload \
    -f infra/main.bicep -p "@$params" -o none
fi
outputs=$(az deployment group show --subscription "$SUBSCRIPTION_ID" -g "$RESOURCE_GROUP" -n aiops-workload --query properties.outputs -o json)
out() { "$PYTHON" -c 'import json,sys; print(json.load(sys.stdin)[sys.argv[1]]["value"], end="")' "$1" <<<"$outputs"; }
# Application Insights, control-plane logs and the alerts that start the agents.
az deployment group create --subscription "$SUBSCRIPTION_ID" -g "$RESOURCE_GROUP" -n aiops-monitoring -f infra/monitoring.bicep \
  -p workspaceName="$(out workspaceName)" aksName="$(out aksName)" mysqlName="$(out mysqlName)" -o none
# Read the connection string directly. As a deployment output it would stay in the deployment history.
telemetry=$(az resource show --subscription "$SUBSCRIPTION_ID" -g "$RESOURCE_GROUP" -n appi-shop --resource-type Microsoft.Insights/components --query properties.ConnectionString -o tsv | tr -d '\r')
[[ -n "$telemetry" ]] || { echo "No connection string for appi-shop" >&2; exit 1; }
if [[ -z "${KUBECTL:-}" ]]; then
  export KUBECONFIG="$PWD/build/kubeconfig"
  az aks get-credentials --subscription "$SUBSCRIPTION_ID" -g "$RESOURCE_GROUP" -n "$(out aksName)" -f "$KUBECONFIG" --overwrite-existing
  kubelogin convert-kubeconfig -l azurecli
fi
kubectl_() { ${KUBECTL:-kubectl} "$@"; }
for try in {1..10}; do # A new role assignment can take a few minutes to reach the cluster.
  kubectl_ apply -k k8s && break
  [[ $try -lt 10 ]] || exit 1
  sleep 30
done
kubectl_ -n shop create configmap shop-telemetry --from-literal=APPLICATIONINSIGHTS_CONNECTION_STRING="$telemetry" --dry-run=client -o yaml | kubectl_ apply -f -
kubectl_ -n shop rollout restart deployment/order-api deployment/payment-api
endpoint=$(out modelEndpoint)
if [[ -n "$endpoint" ]]; then
  kubectl_ apply -f - <<YAML
apiVersion: v1
kind: ServiceAccount
metadata: { name: recommend-api, namespace: shop, annotations: { azure.workload.identity/client-id: "$(out recommendClientId)" } }
---
apiVersion: v1
kind: ConfigMap
metadata: { name: recommend-config, namespace: shop }
data: { MODEL_ENDPOINT: "$endpoint" }
YAML
  kubectl_ apply -f k8s/model/recommend.yaml
fi
echo "Next: az deployment group create -g $RESOURCE_GROUP -n aiops-sre-agent -f infra/sre-agent.bicep -p aksName=$(out aksName) workspaceName=$(out workspaceName)"
