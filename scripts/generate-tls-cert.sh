#!/usr/bin/env bash
set -euo pipefail
if ! command -v openssl >/dev/null 2>&1; then echo 'ERROR: openssl is not installed.' >&2; exit 1; fi
if [[ -f tls.key && -f tls.crt ]]; then
  echo 'TLS files already exist; reusing them.'
else
  openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout tls.key -out tls.crt -subj '/CN=wisecow.local/O=wisecow-assessment' -addext 'subjectAltName=DNS:wisecow.local'
fi
kubectl create secret tls wisecow-tls --cert=tls.crt --key=tls.key -n wisecow --dry-run=client -o yaml | kubectl apply -f -
MINIKUBE_IP=$(minikube ip)
echo "Add this line to /etc/hosts: ${MINIKUBE_IP}  wisecow.local"
echo 'With the documented Traefik NodePort setup, run: curl -k https://wisecow.local:30443'
echo 'Do not commit tls.key or tls.crt; .gitignore excludes them.'
