#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
k() { /usr/local/bin/k3s kubectl -n default "$@"; }
echo "Available memory and disk"
free -m
df -h /var/lib/rancher/k3s
k get nodes
k get pods -l app=heart
k get storageclass local-path
k rollout status deployment/heart --timeout=45s
test "$(k get deployment heart -o jsonpath='{.status.readyReplicas}')" = 2
if ! k get deployment heart-grafana >/dev/null 2>&1; then
  awk '/MemAvailable:/ {exit ($2 < 800000)}' /proc/meminfo
  test "$(df -Pk /var/lib/rancher/k3s | awk 'END {print $4}')" -gt 4194304
fi
if ! k get secret heart-grafana-admin >/dev/null 2>&1; then
  openssl rand -hex 32 | tr -d '\n' | k create secret generic heart-grafana-admin --from-file=password=/dev/stdin
fi
config() {
  local name=$1
  shift
  k create configmap "$name" "$@" --dry-run=client -o yaml | k apply -f -
}
config heart-prometheus-config --from-file=prometheus.yml --from-file=rules.yml
config heart-grafana-config --from-file=dashboard.json
config heart-source --from-file=datasource.yml
config heart-provider --from-file=provider.yml
hash=$(sha256sum *.yml dashboard.json | sha256sum | cut -c1-16)
sed "s/CONFIG_HASH/$hash/g" heart.yaml | k apply -f -
for app in heart-prometheus heart-grafana; do
  if ! k rollout status "deployment/$app" --timeout=240s; then
    k get pods -l app="$app" -o wide
    k describe pods -l app="$app" | tail -12
    k logs "deployment/$app" --tail=8 || true
    exit 1
  fi
done
k get pods,svc,pvc -l 'app in (heart,heart-prometheus,heart-grafana)'
k get svc heart-prometheus heart-grafana
k get pvc heart-prometheus heart-grafana
