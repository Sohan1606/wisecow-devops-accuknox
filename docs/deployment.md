# Deployment — manifests IMPLEMENTED; runtime deployment PENDING

## CI build and smoke test
Push to `main` to run lint, GHCR build/push, smoke test, and Python tests. Pull requests build without pushing and omit the smoke test. Verify actual Actions status and GHCR package before relying on an image.

## Optional automated Kubernetes deployment
The workflow includes a `deploy` job gated by repository variable `ENABLE_K8S_DEPLOY=true`. Since this is a public repository, do not enable it on a persistent/general-purpose self-hosted runner. It requires a dedicated single-use/ephemeral Linux self-hosted runner labeled `wisecow-ephemeral`, a protected `assessment-deploy` GitHub Environment with required reviewers and protected-branch restriction, `KUBECONFIG_B64` Actions secret, a reachable cluster, preinstalled Traefik, and image-pull access to GHCR. It substitutes the commit-tagged image, generates a temporary self-signed certificate, applies namespace/secret/deployment/service/ingress, and waits for rollout. It cleans up the runner's kubeconfig and temporary key/certificate. This job has not been run; a kubeconfig in Actions is a high-impact credential and must be restricted/rotated appropriately. No public hosted runner deployment is configured.

## Local Kubernetes deployment
First ensure the image is available from GHCR (or adapt pull policy/image loading for a local image), replace `__GHCR_USERNAME__` in deployment.yaml, install Traefik and its `traefik` IngressClass, and create the namespace. Run `kubectl apply --dry-run=client -f` on each applicable manifest before applying it. Then:

```sh
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/ingress.yaml
kubectl rollout status deployment/wisecow -n wisecow --timeout=120s
bash scripts/generate-tls-cert.sh
```

For the documented Traefik NodePort configuration, after adding the printed Minikube IP to `/etc/hosts`, test with `curl -k https://wisecow.local:30443`. The certificate is self-signed.

KubeArmor policy is a separate optional resource. Install KubeArmor and its CRD first, inspect compatibility and enforcement impact, and test in a disposable cluster. No cluster deployment has been executed in this workspace.
