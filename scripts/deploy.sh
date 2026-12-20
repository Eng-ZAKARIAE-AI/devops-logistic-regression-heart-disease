set -euo pipefail
[[ "$IMAGE" =~ ^ghcr.io/[a-z0-9._/-]+@sha256:[0-9a-f]{64}$ ]]
manifest=$(sed "s|HEART_IMAGE|$IMAGE|" k8s/app.yaml | base64 -w0)
result=$(az vm run-command invoke -g rg-heart-demo -n heart-k3s \
  --command-id RunShellScript --scripts "set -e
  echo '$manifest' | base64 -d | /usr/local/bin/k3s kubectl apply -f -
  /usr/local/bin/k3s kubectl rollout status deployment/heart --timeout=180s
  /usr/local/bin/k3s kubectl get pods -l app=heart -o 'custom-columns=IMAGE:.status.containerStatuses[0].imageID'
  echo HEART_OK" --query 'value[].message' -o tsv)
echo "$result"
grep -q '^HEART_OK' <<< "$result"
curl -f --retry 10 --retry-all-errors --retry-delay 3 "$APP_URL/health"
python3 scripts/smoke.py "$APP_URL" "$GITHUB_SHA"
