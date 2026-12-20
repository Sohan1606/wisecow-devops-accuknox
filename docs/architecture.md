# Architecture — IMPLEMENTED; runtime validation PENDING

## System overview — IMPLEMENTED
```text
Developer → GitHub → Actions (lint → build/push → smoke; Python tests) → GHCR
                                                        ↓
Client → Traefik Ingress (TLS secret) → ClusterIP Service → 2 Wisecow pods
                                                   KubeArmorPolicy selects app=wisecow
```

## Container layer — IMPLEMENTED; Docker build PENDING
The image uses the pinned Debian 13.8 slim tag to use stable Debian packages for `fortune-mod` (provides `fortune`), `fortunes-min` (the small quote database), `cowsay`, `bash`, and `netcat-openbsd`. `fortunes-min` is included because disabling recommended packages would otherwise omit the fortune data. Apt removes its package index after installation. `/usr/games` is added to PATH because Debian places fortune/cowsay there. `/app` is owned by UID/GID 65534 so the upstream runtime can create its FIFO and response file without root; the entrypoint uses `/bin/bash` to match its Bash script. A Bash `/dev/tcp` healthcheck avoids adding wget/curl. Root filesystem remains writable because the unchanged upstream script uses a FIFO and response file.

## Kubernetes layer — IMPLEMENTED; cluster application PENDING
A ClusterIP service exposes port 80 internally and targets the container's 4499. A Traefik Ingress provides host routing and TLS termination without exposing a NodePort or requiring a paid cloud LoadBalancer. Traefik must be installed separately with an IngressClass named `traefik`; the manifest alone does not configure HTTPS redirection. The deployment requests/limits CPU and memory and uses rolling updates with zero unavailable replicas.

## CI/CD layer — IMPLEMENTED; Actions run PENDING
`lint` gates image build/push and Python tests. Smoke testing depends on image publication and runs only on push (PR builds do not push). `python-tests` independently depends on lint. The workflow uses the built-in GitHub Actions token and does not require a PAT secret for GHCR publication when package permissions are configured.

## Security layer — IMPLEMENTED; runtime enforcement PENDING
Pod `runAsNonRoot`, UID/GID 65534 prevent root identity; `allowPrivilegeEscalation: false` blocks gaining privileges via exec; `capabilities.drop: [ALL]` removes ambient Linux capabilities. `readOnlyRootFilesystem` is false because upstream runtime writes files. Resource limits constrain CPU/memory use.

KubeArmor is an open-source runtime security system. eBPF provides programmable kernel instrumentation; Linux Security Modules (LSM) offer kernel security hooks. A KubeArmorPolicy selects labeled pods and declares process, file, and network actions, subject to the installed KubeArmor version and supported enforcement backend. This company-specific integration is relevant because AccuKnox develops KubeArmor. This project's policy intentionally does not block `/bin/bash`, `/bin/sh`, `nc`, or `wget`; Wisecow needs its shell and netcat server, and the image healthcheck uses wget. It blocks only curl (not installed in this image) plus sensitive file paths and raw protocol traffic. The policy remains unverified and should be tested with the selected KubeArmor release before enforcement.

## TLS layer — IMPLEMENTED; cluster TLS test PENDING
The helper creates a 2048-bit RSA self-signed certificate with DNS SAN `wisecow.local`, then pipes a client-side generated Secret manifest to `kubectl apply`. Ingress references `wisecow-tls`. Private key and certificate are ignored by Git. Self-signed trust warning is expected.

## PS2 scripts — IMPLEMENTED; unit tests/runtime checks pending
Scripts use only Python standard library for portability. CPU utilization derives from deltas between two `/proc/stat` samples with a one-second interval. Memory reads MemTotal/MemAvailable; disk uses `statvfs`; processes count numeric `/proc` entries with `ps` fallback. HTTP checks use urllib, explicit no-redirect behavior, timeout, retries, and optional TLS verification bypass.
