#!/usr/bin/env bash
# Starts or ends a demo fault. Usage: scripts/demo.sh break|restore order|oom|model
# order: release 1.1.0 with a wrong payment address -> order-api returns HTTP 500 (Sev1 alert)
# oom:   report-worker needs 200 MiB with a 64 MiB limit -> OOMKilled (Sev2 alert)
# model: a traffic burst above the deployment quota -> real HTTP 429 (Sev2 alert)
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -z "${KUBECTL:-}" ]]; then # Only ever touch the demo cluster, never the current kubectl context.
  export KUBECONFIG="$PWD/build/kubeconfig"
  [[ -f "$KUBECONFIG" ]] || { echo "build/kubeconfig is missing. Run: SKIP_INFRA=1 scripts/deploy-workload.sh" >&2; exit 1; }
fi
k() { ${KUBECTL:-kubectl} -n shop "$@"; }
note() { k annotate deployment "$1" kubernetes.io/change-cause="$2" --overwrite; }
case "${1:-} ${2:-}" in
  "break order")   k set env deployment/order-api RELEASE=1.1.0 PAYMENT_URL=http://payment-apl:8080/pay; note order-api "release 1.1.0" ;;
  "restore order") k set env deployment/order-api RELEASE=1.0.0 PAYMENT_URL=http://payment-api:8080/pay; note order-api "release 1.0.0 (rollback)" ;;
  "break oom")     k apply -f k8s/break-oom.yaml ;;
  "restore oom")   k delete -f k8s/break-oom.yaml --ignore-not-found ;;
  "break model")   k set env deployment/modelgen BURST=10 INTERVAL=2 ;;
  "restore model") k set env deployment/modelgen BURST=1 INTERVAL=60 ;;
  *) sed -n 2,6p "$0"; exit 2 ;;
esac
date -u +'%FT%TZ  '"$1 $2"
