# Copy/paste runbook — IMPLEMENTED; environment-dependent steps are marked

Run commands from the project root (`cd wisecow-devops-accuknox`). Commands that create/push a GitHub repository require your own GitHub account and credentials; no credentials are stored here.

## 1. Verify the local Python tools

```sh
python3 --version
python3 -m unittest discover -s tests -v
python3 scripts/system_health_monitor.py
python3 scripts/system_health_monitor.py --cpu 1 --mem 1 --disk 1
python3 scripts/app_health_checker.py --url https://httpbin.org/status/200
python3 scripts/app_health_checker.py --url https://httpbin.org/status/500
```

The low-threshold monitor and HTTP 500 checks intentionally return exit code 1. Their non-zero status means an alert/down condition, not a script crash. The HTTP tests need network access; unit tests do not.

## 2. Docker — requires Docker installed and running

```sh
docker build -t wisecow:local .
docker images wisecow:local
docker run -d -p 4499:4499 --name wisecow-test wisecow:local
curl -i http://localhost:4499
docker stop wisecow-test
docker rm wisecow-test
```

Expected HTTP status is 200 and the response should include cowsay output. These commands have not been run in the authoring environment.

## 3. Kubernetes — requires Docker, kubectl, and Minikube

```sh
minikube start --driver=docker --cpus=2 --memory=4096
kubectl cluster-info
helm repo add traefik https://traefik.github.io/charts
helm repo update
kubectl create namespace traefik --dry-run=client -o yaml | kubectl apply -f -
helm upgrade --install traefik traefik/traefik --namespace traefik \
  --set service.type=NodePort \
  --set ports.web.nodePort=30080 \
  --set ports.websecure.nodePort=30443
kubectl get ingressclass traefik
kubectl apply -f k8s/namespace.yaml
kubectl get namespace wisecow
kubectl apply --dry-run=client -f k8s/deployment.yaml
kubectl apply --dry-run=client -f k8s/service.yaml
kubectl apply --dry-run=client -f k8s/ingress.yaml
```

Before applying the Deployment, replace `__GHCR_USERNAME__` in `k8s/deployment.yaml` with your GitHub username and make the referenced image available to the cluster. Build and publish it with the GitHub Actions workflow after you have set up your repository, or use a locally built image and configure Minikube image loading/pull policy accordingly.

```sh
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/ingress.yaml
kubectl rollout status deployment/wisecow -n wisecow --timeout=120s
kubectl get pods -n wisecow
kubectl get services -n wisecow
# Optional HTTP test through the Kubernetes Service (port-forward)
kubectl port-forward svc/wisecow 8080:80 -n wisecow
```

With port-forward running in one terminal, test from a second terminal:

```sh
curl -i http://localhost:8080
```

## 4. TLS — requires OpenSSL, kubectl, Minikube and a working ingress controller

```sh
bash scripts/generate-tls-cert.sh
```

The script creates ignored local files `tls.key` and `tls.crt`, applies/updates the `wisecow-tls` Secret, then prints the Minikube host mapping. Add that mapping to `/etc/hosts` using an editor with administrator permissions, then run:

```sh
curl -k https://wisecow.local:30443
kubectl get secret wisecow-tls -n wisecow
```

`-k` is needed for this self-signed certificate. **Never add `tls.key` or `tls.crt` to Git.**

## 5. GitHub repository and push — perform in your GitHub account

Create a **public** repository named `wisecow-devops-accuknox` in GitHub, as required for this submission. Review the repository contents for secrets and personal data before publishing. From the project directory, after replacing `YOUR_GITHUB_USERNAME` with your actual username:

```sh
git init
git add .
git status --short
git commit -m "Build Wisecow DevOps assessment project"
git branch -M main
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/wisecow-devops-accuknox.git
git push -u origin main
```

Git prompts for authentication; use GitHub's supported credential manager or SSH setup. Do not put a PAT in a command, file, or remote URL. The workflow uses the GitHub-provided `GITHUB_TOKEN`, not a committed token. Verify Actions and GHCR on GitHub after the push; no run or package publication is claimed by this project draft.

### Optional automated Kubernetes deployment
Only enable this for a cluster you control and after reviewing the public-repository runner risk. Configure the `assessment-deploy` GitHub Environment with required reviewers and restrict it to protected `main`; use a dedicated, single-use/ephemeral Linux runner carrying the `wisecow-ephemeral` label, with only necessary cluster access. Set repository Actions variable `ENABLE_K8S_DEPLOY` to `true` and add `KUBECONFIG_B64` as an Actions secret. Do not use a persistent/general-purpose self-hosted runner for this public repository. The cluster must already have Traefik configured and be able to pull the published GHCR package. This optional job has not been executed here.

## 6. Optional KubeArmor policy — review first

`k8s/kubearmor-policy.yaml` requires KubeArmor and its CRD installed. Review its process blocks for compatibility with the container before applying. Do not apply it to a workload without understanding the impact.
