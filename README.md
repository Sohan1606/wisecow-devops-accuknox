# Wisecow DevOps Assessment — IMPLEMENTED; TESTED status below
Containerize Wisecow, deploy it to Kubernetes with TLS and CI/CD, and demonstrate host/application health checks and runtime policy. For copy/paste setup commands, see [RUNBOOK.md](RUNBOOK.md).

## Architecture Diagram — IMPLEMENTED
```text
GitHub → GitHub Actions → GHCR → Kubernetes Cluster → Traefik Ingress → wisecow Pod (KubeArmor policy)
```

## Features — IMPLEMENTED; NOT YET VERIFIED IN A RUNTIME
- [ ] Docker containerization (Debian 13.8 slim, non-root)
- [ ] Kubernetes Deployment (2 replicas, rolling update)
- [ ] Kubernetes Service (ClusterIP)
- [ ] Traefik Ingress Controller (not installed or runtime-tested)
- [ ] TLS/HTTPS (self-signed cert, K8s Secret)
- [ ] GitHub Actions CI/CD (lint → build → smoke-test → python-tests)
- [ ] GHCR image registry
- [ ] KubeArmor Zero-Trust security policy
- [ ] System Health Monitor (PS2 Obj 1)
- [ ] Application Health Checker (PS2 Obj 4)
- [ ] Unit tests (stdlib only)

## Prerequisites — IMPLEMENTED; versions depend on local installation
Check versions: `docker --version`, `kubectl version --client`, `minikube version`, `python3 --version`.

## Quick Start — IMPLEMENTED; NOT RUNTIME-TESTED
1. Clone this repository and configure your GHCR username/image in `k8s/deployment.yaml` (replace `__GHCR_USERNAME__`).
2. Start a local cluster: `minikube start --driver=docker --cpus=2 --memory=4096`; install Traefik as described in `RUNBOOK.md`.
3. Build/tag/push the container using your own registry credentials, or use the workflow after configuring GitHub.
4. `kubectl apply -f k8s/namespace.yaml`; run `kubectl apply --dry-run=client -f` on each namespaced manifest before applying it.
5. Apply deployment, service, ingress; create TLS using `bash scripts/generate-tls-cert.sh` after cluster and ingress are ready.
6. Ensure Traefik is installed with an IngressClass named `traefik`; add the printed Minikube IP mapping to `/etc/hosts`; with the RUNBOOK NodePort setup, test `curl -k https://wisecow.local:30443`. The Ingress manifest does not install Traefik or configure HTTP-to-HTTPS redirection.

## GitHub Actions Pipeline — IMPLEMENTED; NOT RUN
| Job | Trigger | Purpose | Status |
|---|---|---|---|
| lint | Push/PR to main | ShellCheck Wisecow and TLS script | Pending remote run |
| build-and-push | After lint | Build and publish GHCR image on push | Pending remote run |
| smoke-test | Push to main | Verify published container returns HTTP 200 | Pending remote run |
| python-tests | After lint | Run stdlib unit tests | Pending remote run |
| deploy | Push to main when `ENABLE_K8S_DEPLOY=true` | Apply to cluster only via gated, ephemeral self-hosted runner; requires protected environment, `KUBECONFIG_B64` | Pending setup and remote run |

## Kubernetes Security — IMPLEMENTED; NOT ENFORCED/TESTED
Pods run as UID/GID 65534, disallow privilege escalation, and drop Linux capabilities. `readOnlyRootFilesystem` is explicitly false because the upstream server creates a FIFO and removes/creates a response file at runtime. KubeArmor policy is supplied separately and requires KubeArmor installed in the cluster.

## PS2 Scripts Usage — IMPLEMENTED; TESTING PENDING
System monitor examples:
```sh
python3 scripts/system_health_monitor.py
python3 scripts/system_health_monitor.py --cpu 75 --mem 80 --disk 90 --procs 300
python3 scripts/system_health_monitor.py --interval 60 --log system_health.log
```
Application checker examples:
```sh
python3 scripts/app_health_checker.py --url https://example.com
python3 scripts/app_health_checker.py --url https://example.com http://localhost:8080 --retries 2
python3 scripts/app_health_checker.py --url https://wisecow.local --insecure --interval 60
```

## Evidence — PENDING
No screenshots or runtime evidence have been captured; do not treat filenames/placeholders as proof.

| Screenshot | What it would prove | Status |
|---|---|---|
| `01-docker-build-success.png` | Local image build | Pending (Docker unavailable here) |
| `02-docker-run-curl.png` | Container HTTP response | Pending |
| `03-k8s-pods-running.png` | Two running pods | Pending (kubectl/Minikube unavailable here) |
| `04-k8s-services.png` | Service state | Pending |
| `05-curl-http-wisecow-local.png` | Local HTTP response | Pending |
| `06-ci-pipeline-green.png` | Green Actions workflow | Pending (repository not provisioned) |
| `07-ghcr-image-published.png` | Published GHCR image | Pending |
| `08-curl-https-tls.png` | HTTPS response | Pending |
| `09-system-health-output.png` | Monitor output | Pending |
| `10-system-health-alert.png` | Threshold alert | Pending |
| `11-app-health-up.png` | Successful endpoint check | Pending |
| `12-app-health-down.png` | Failed endpoint check | Pending |
| `13-unit-tests-pass.png` | Passing unit tests | Pending |

## Known Limitations — IMPLEMENTED
Self-signed TLS produces trust warnings. KubeArmor policy only has effect when KubeArmor is installed and its CRD/runtime support are present. Deployment has not been tested on Minikube or a production cluster. Upstream script is copied unchanged and should be reviewed for its shell/network behavior before production use.

## License — IMPLEMENTED
Apache-2.0; see [LICENSE](LICENSE).

## Author — PENDING
Author name and GitHub profile URL intentionally left blank pending user-provided details.
