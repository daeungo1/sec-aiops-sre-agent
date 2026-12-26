#!/usr/bin/env bash
# Starts or ends a demo fault. Usage: scripts/demo.sh break|restore order|oom|model|slow|change|network
# order: release 1.1.0 with a wrong payment address -> order-api returns HTTP 500 (Sev1 alert)
# oom:   report-worker needs 200 MiB with a 64 MiB limit -> OOMKilled (Sev2 alert)
# model: a traffic burst above the deployment quota -> real HTTP 429 (Sev2 alert)
# slow:  payment-api 1.1.0 answers 1.2 seconds late -> order p95 above the target, no errors (Sev3 alert)
# change:  backup retention of the MySQL server 7 -> 10 days -> change-detected (Sev4 alert)
# network: a rule for an internal range in the unused NSG -> network-exposure-changed (Sev4 alert)
# change and network need RESOURCE_GROUP, and SUBSCRIPTION_ID if it is not the current subscription.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -z "${KUBECTL:-}" && ! "${2:-}" =~ ^(change|network)$ ]]; then # Only ever touch the demo cluster, never the current kubectl context.
  export KUBECONFIG="$PWD/build/kubeconfig"
  [[ -f "$KUBECONFIG" ]] || { echo "build/kubeconfig is missing. Run: SKIP_INFRA=1 scripts/deploy-workload.sh" >&2; exit 1; }
fi
k() { ${KUBECTL:-kubectl} -n shop "$@"; }
rg() { az "$@" -g "${RESOURCE_GROUP:?}" ${SUBSCRIPTION_ID:+--subscription "$SUBSCRIPTION_ID"} </dev/null; }
first() { az resource list -g "${RESOURCE_GROUP:?}" ${SUBSCRIPTION_ID:+--subscription "$SUBSCRIPTION_ID"} --resource-type "$1" --query "[0].name" -o tsv </dev/null | tr -d '\r'; }
retention() { rg mysql flexible-server update -n "$(first Microsoft.DBforMySQL/flexibleServers)" --backup-retention "$1" -o none; }
nsg() { first Microsoft.Network/networkSecurityGroups; }
note() { k annotate deployment "$1" kubernetes.io/change-cause="$2" --overwrite; }
case "${1:-} ${2:-}" in
  "break order")   k set env deployment/order-api RELEASE=1.1.0 PAYMENT_URL=http://payment-apl:8080/pay; note order-api "release 1.1.0" ;;
  "restore order") k set env deployment/order-api RELEASE=1.0.0 PAYMENT_URL=http://payment-api:8080/pay; note order-api "release 1.0.0 (rollback)" ;;
  "break oom")     k apply -f k8s/break-oom.yaml ;;
  "restore oom")   k delete -f k8s/break-oom.yaml --ignore-not-found ;;
  "break model")   k set env deployment/modelgen BURST=10 INTERVAL=2 ;;
  "restore model") k set env deployment/modelgen BURST=1 INTERVAL=60 ;;
  "break slow")    k set env deployment/payment-api RELEASE=1.1.0 SLOW_MS=1200; note payment-api "release 1.1.0" ;;
  "restore slow")  k set env deployment/payment-api RELEASE=1.0.0 SLOW_MS-; note payment-api "release 1.0.0 (rollback)" ;;
  "break change")   retention 10 ;;
  "restore change") retention 7 ;;
  "break network")   rg network nsg rule create --nsg-name "$(nsg)" -n allow-internal-app --priority 200 --direction Inbound --access Allow \
                       --protocol Tcp --source-address-prefixes 10.0.0.0/8 --destination-port-ranges 8080 -o none ;;
  "restore network") rg network nsg rule delete --nsg-name "$(nsg)" -n allow-internal-app ;;
  *) sed -n 2,11p "$0"; exit 2 ;;
esac
date -u +'%FT%TZ  '"$1 $2"
