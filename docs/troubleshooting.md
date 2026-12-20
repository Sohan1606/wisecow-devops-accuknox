# Troubleshooting — IMPLEMENTED; scenarios not runtime-verified

- **Image pull fails:** check `__GHCR_USERNAME__` substitution, image tag, and package visibility/pull credentials.
- **Pods fail probes:** inspect `kubectl describe pod` and `kubectl logs`; ensure container port 4499 is available and image starts.
- **Ingress does not route:** verify ingress addon/controller, ingress address, host mapping, and service endpoints.
- **TLS secret missing:** ensure namespace exists, OpenSSL/kubectl context are available, then rerun TLS helper. Keep key material out of Git.
- **KubeArmor resource rejected:** confirm CRD installation/version and inspect policy schema compatibility before apply.
- **System monitor reports an error:** run on Linux with `/proc`; macOS/Windows do not provide Linux procfs semantics.
- **Health check reports DOWN:** inspect URL, redirect behavior (redirects are intentionally not followed), TLS trust, timeout, and retries. Use `--insecure` only for diagnostics.
