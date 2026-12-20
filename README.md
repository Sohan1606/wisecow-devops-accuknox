# Wisecow DevOps Assessment

**AccuKnox India Private Limited — DevOps Engineer Trainee assessment project**

Containerized the upstream Wisecow application, published it to GHCR through GitHub Actions, and validated a two-replica local Kubernetes deployment with Traefik Ingress and self-signed TLS. Includes standard-library system and application health-check scripts.

> Status is based on commands and outputs observed during the project run on the contributor's Windows 11 machine with Docker Desktop and Minikube. The TLS endpoint was tested with `curl -k`; certificate trust validation was not performed. KubeArmor enforcement and the optional remote Kubernetes deploy job have not been tested.

## Verified results

| Area | Result | Verification |
|---|---|---|
| Container build and runtime | **PASS** | `docker build -t wisecow:local .`; HTTP 200 with cowsay response; container health `healthy`; image user `65534:65534` |
| Python unit tests | **PASS — 17 tests** | `py -3 -m unittest discover -s tests -v` on Windows; output saved under `docs/evidence/logs/unit-tests.txt` |
| Local Kubernetes | **PASS** | Minikube v1.39.0 / Kubernetes v1.37.0; Wisecow Deployment rollout succeeded with two `Running`, `1/1 Ready` pods |
| Service access | **PASS** | `kubectl port-forward` to the Wisecow Service returned HTTP 200 and cowsay output |
| Traefik Ingress | **PASS** | Traefik chart 43.3.0 deployed; IngressClass `traefik`; request with `Host: wisecow.local` returned HTTP 200 and cowsay output |
| HTTPS | **PASS, self-signed** | TLS Secret `wisecow-tls` created; HTTPS request returned HTTP 200 using `curl -k` |
| Health scripts | **PASS for demonstrated checks** | System monitor emitted normal metrics and low-threshold alerts; app checker marked Wisecow HTTP 200 UP and a refused local port DOWN |
| GitHub Actions and GHCR | **PASS for latest observed workflow** | Latest Actions run shown green; `docker pull ghcr.io/sohan1606/wisecow:latest` completed successfully |
| KubeArmor runtime enforcement | **NOT TESTED** | Policy manifest is included; KubeArmor was not installed/applied for enforcement verification |
| Automated Kubernetes deploy job | **NOT TESTED / DISABLED BY DEFAULT** | Requires protected environment, secret kubeconfig, and dedicated ephemeral self-hosted runner |

## Architecture

```text
Git push to main
       │
       ▼
GitHub Actions ── lint ──┬── Python unit tests
                         └── build and publish image ── smoke test
                                        │
                                        ▼
                              GitHub Container Registry
                                        │
                                        ▼
                              Local Minikube cluster
                                        │
Client ── HTTPS/TLS ── Traefik Ingress ── ClusterIP Service ── 2 Wisecow pods
                                                          └── KubeArmor policy (manifest only)
```

## Repository layout

```text
.github/workflows/ci-cd.yml       GitHub Actions lint, build/push, smoke, tests, optional deploy
k8s/                              Namespace, Deployment, Service, Traefik Ingress, KubeArmor policy
scripts/                          TLS helper and Python health checks
tests/                            Standard-library unittest suite
docs/evidence/logs/               Captured command outputs and test logs
docs/evidence/screenshots/        Captured terminal evidence
Dockerfile                        Debian 13.8 slim, non-root image
wisecow.sh                        Upstream Wisecow script (kept unmodified)
RUNBOOK.md                        Copy/paste setup and execution steps
```

## Container

The Dockerfile uses `debian:13.8-slim` and installs the runtime packages `fortune-mod`, `fortunes-min`, `cowsay`, `bash`, and `netcat-openbsd`. `/usr/games` is added to `PATH` for Debian's `fortune` and `cowsay`. The app directory is owned by UID/GID 65534 because the upstream server creates a FIFO and response file there. The process runs as non-root. A Bash `/dev/tcp` healthcheck tests the listener without adding curl or wget.

Build and run locally:

```sh
docker build -t wisecow:local .
docker run -d -p 4499:4499 --name wisecow-test wisecow:local
curl -i http://localhost:4499
docker inspect --format '{{.State.Health.Status}}' wisecow-test
docker stop wisecow-test && docker rm wisecow-test
```

## Kubernetes and Traefik

The Deployment specifies two replicas, rolling updates, CPU/memory requests and limits, probes, non-root execution, no privilege escalation, and dropped Linux capabilities. `readOnlyRootFilesystem` remains false because the upstream app writes its FIFO and response file. The Service is ClusterIP; Traefik provides HTTP/HTTPS ingress without a cloud LoadBalancer.

The local deployment was tested on Minikube with the locally built image (`wisecow:local`, `IfNotPresent`). The image setting in the tracked Deployment may need changing for your environment; for GHCR, use a lowercase image owner and an accessible package. Run client dry-runs before applying manifests:

```sh
kubectl apply --dry-run=client -f k8s/deployment.yaml
kubectl apply --dry-run=client -f k8s/service.yaml
kubectl apply --dry-run=client -f k8s/ingress.yaml
```

The tested local Ingress used Traefik chart 43.3.0, NodePorts 30080/30443, and host `wisecow.local`. See [RUNBOOK.md](RUNBOOK.md) for Windows/Minikube commands.

## TLS

`scripts/generate-tls-cert.sh` creates a one-year self-signed RSA certificate with `wisecow.local` SAN, then applies it as Kubernetes Secret `wisecow-tls`. The demonstrated request returned HTTP 200 with `curl -k`. `-k` disables certificate verification, so this demonstrates TLS routing/termination, **not certificate trust**. Keep `tls.key` and `tls.crt` out of Git; `.gitignore` excludes them.

## GitHub Actions and GHCR

On pushes and pull requests to `main`, the workflow runs ShellCheck, Python tests, and builds the image. Pushes publish `ghcr.io/<lowercase-owner>/wisecow:latest` and a commit-SHA tag; the push workflow then pulls the image and runs an HTTP smoke test. The lowercase transformation is needed because GHCR image paths must be lowercase.

The optional Kubernetes deploy job is gated by `ENABLE_K8S_DEPLOY=true`. It is not needed for the verified local deployment and should only be enabled with a protected GitHub Environment, approval requirements, a dedicated ephemeral self-hosted runner, and a narrowly scoped kubeconfig secret. Do not use a persistent/general-purpose runner for a public repository.

## Health scripts

Both scripts use only Python's standard library.

System monitor (Linux `/proc` required; run under Linux/WSL or a Linux container on Windows):

```sh
python3 scripts/system_health_monitor.py
python3 scripts/system_health_monitor.py --cpu 1 --mem 1 --disk 1
python3 scripts/system_health_monitor.py --interval 60 --log system_health.log
```

Application checker:

```sh
python3 scripts/app_health_checker.py --url https://example.com
python3 scripts/app_health_checker.py --url https://example.com http://localhost:8080 --retries 2
python3 scripts/app_health_checker.py --url https://wisecow.local --insecure
```

`--insecure` disables TLS verification and is for local self-signed testing only. Redirects are not followed by default. A failed URL check returns exit code 1.

Run the unit tests:

```sh
python3 -m unittest discover -s tests -v
```

## KubeArmor

`k8s/kubearmor-policy.yaml` is an optional runtime policy for pods labeled `app: wisecow`. It avoids blocking the shell and `nc` used by the application. The policy has **not** been applied or validated against a KubeArmor installation; inspect compatibility and test in a disposable cluster before enforcement. KubeArmor installation is separate from this project.

## Evidence

Evidence files are in [`docs/evidence/`](docs/evidence/). Screenshots currently include Docker runtime, Kubernetes/HTTPS, system monitor, application checker, and unit-test captures. Combined screenshots are named to indicate that they contain more than one output. Command logs are under `docs/evidence/logs/`. No screenshot is claimed for an event unless the corresponding real capture is present.

## Known limitations

- TLS uses a self-signed certificate and the demonstrated curl bypassed trust validation.
- The `/proc`-based system monitor is for Linux; Windows users need WSL or a Linux container.
- KubeArmor policy enforcement has not been tested.
- The optional CI Kubernetes deploy job has not been tested and needs a securely isolated runner and cluster credentials.
- Minikube is a local development/test cluster; this is not production-cloud deployment evidence.

## License

Apache License 2.0. See [LICENSE](LICENSE).

## Author

GitHub: [@Sohan1606](https://github.com/Sohan1606). Personal name/details not added because they were not provided.
