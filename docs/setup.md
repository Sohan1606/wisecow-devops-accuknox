# Setup — IMPLEMENTED; cluster setup and runtime testing PENDING

1. Install Docker, kubectl, Minikube, Helm 3, OpenSSL, and Python 3.11+; check versions using README commands plus `helm version`.
2. Clone this repository. Replace `__GHCR_USERNAME__` in `k8s/deployment.yaml` with your registry owner. Ensure the image is accessible to the cluster (public GHCR package or a configured pull secret).
3. Start Minikube: `minikube start --driver=docker --cpus=2 --memory=4096`.
4. Install Traefik using the NodePort commands in `RUNBOOK.md`; check that the cluster has an `IngressClass` named `traefik`.
5. Apply namespace and run `kubectl apply --dry-run=client -f` on each Kubernetes manifest before applying it.
6. Apply deployment/service/ingress and wait for rollout. Run the TLS helper after namespace exists.
7. Add the printed Minikube IP to `/etc/hosts`, then test the HTTPS NodePort URL, `curl -k https://wisecow.local:30443`.

The certificate is self-signed, so `-k` bypasses client trust checking; do not use this as a production trust configuration. Keep `tls.key`, `tls.crt`, `.env`, kubeconfig files, and registry credentials out of Git.

## Optional Actions deployment — PENDING setup and verification
The workflow's deployment job is conditional. For this public repository, only enable it with a dedicated ephemeral single-use Linux self-hosted runner labeled `wisecow-ephemeral`, and a protected `assessment-deploy` Environment requiring reviewer approval and restricted to protected `main`. Configure repository variable `ENABLE_K8S_DEPLOY` to `true` and add a base64-encoded kubeconfig as Actions secret `KUBECONFIG_B64`. The cluster must already have Traefik installed and be able to pull the GHCR image (make the package public or configure an image pull secret). This job generates and applies an ephemeral self-signed TLS secret. It has not been run or verified from this workspace.
