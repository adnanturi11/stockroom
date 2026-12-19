# Step-by-step guide

Commands are for Windows PowerShell unless marked **(WSL)**. Ansible does not run on native Windows: install
WSL (`wsl --install`, Ubuntu) and run the Ansible step there. Everything else works in PowerShell.

## 0. Install once
Git, Docker Desktop, Python 3.12, VS Code, AWS CLI v2, Terraform, and WSL Ubuntu (with `sudo apt install -y ansible`).

## 1. Run it locally (proves the app + Docker work)
```powershell
docker compose up --build
```
Open http://localhost:8080, add a product. API: http://localhost:5000/api/items, metrics: http://localhost:5000/metrics.
Stop with Ctrl+C (`docker compose down -v` also removes the data).

Run the tests:
```powershell
cd backend ; python -m venv .venv ; .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt ; python -m pytest --cov=app
```
Screenshots to keep: running site, `docker ps`, pytest result.

## 2. GitHub
1. Create an empty repository `stockroom` on github.com.
2. In this folder:
```powershell
git init ; git add . ; git commit -m "Initial commit: three-tier Stockroom"
git branch -M main
git remote add origin https://github.com/<you>/stockroom.git
git push -u origin main
git checkout -b develop ; git push -u origin develop
```
3. Settings > Branches > add rule for `main` (require a pull request). Do your later changes on a branch and merge by pull request.

## 3. CI pipeline (GitHub Actions)
Pushing already starts `.github/workflows/ci.yml`. Open the **Actions** tab. Jobs: backend tests, Trivy scan,
Playwright end-to-end tests, then build + Trivy-scan + push both images to ghcr.io.
After the first successful run on `main`: GitHub profile > Packages > open `stockroom-backend` and
`stockroom-frontend` > Package settings > **Change visibility to Public** (so the server can pull them).

### SonarQube
Quickest: SonarCloud (free). sonarcloud.io > log in with GitHub > import the repo > note the *organization key*.
Edit `sonar-project.properties` and add `sonar.organization=<key>` and `sonar.host.url=https://sonarcloud.io`.
Create a token (My Account > Security). In GitHub: Settings > Secrets > Actions: `SONAR_TOKEN`, `SONAR_HOST_URL` (`https://sonarcloud.io`).
Settings > Variables > Actions: `SONAR_ENABLED` = `true`. Push again; the "Code quality" job now runs.
(Self-hosted alternative: `docker run -d -p 9000:9000 sonarqube:community`, but GitHub's runners cannot reach your laptop.)

### Trivy
Already in the pipeline (code/dependencies/secrets/config, then each image). Open the job logs and screenshot the tables.
To make findings fail the build, change `exit-code: "0"` to `"1"`.

## 4. AWS: create the server with Terraform
1. AWS Console > IAM > Users > create a user with programmatic access (for the project: AdministratorAccess is simplest) > create an access key.
2. `aws configure` (key, secret, region `us-east-1`).
3. Create an SSH key: `ssh-keygen -t ed25519 -f $HOME\.ssh\stockroom` (no passphrase for the demo).
4. Find your IP: https://checkip.amazonaws.com
```powershell
cd terraform
copy terraform.tfvars.example terraform.tfvars      # put your IP/32 in admin_cidr
# if your key is not in ~/.ssh/stockroom, also set public_key_path / private_key_path
terraform init
terraform plan
terraform apply
```
It creates a security group, key pair, a t3.medium Ubuntu server, an Elastic IP, and writes `ansible/inventory.ini`.
Note the `server_ip` output. (Cost is about 4 cents/hour: run `terraform destroy` when you finish.)

## 5. Ansible: install Kubernetes and deploy
**(WSL)** The private key must be readable by WSL: `cp /mnt/c/Users/<you>/.ssh/stockroom ~/.ssh/ && chmod 600 ~/.ssh/stockroom`
and edit the path in `ansible/inventory.ini`.
```bash
cd /mnt/c/path/to/stockroom/ansible
export GITHUB_OWNER=<your-github-username>
ansible all -m ping                 # should answer "pong"
ansible-playbook playbook.yml
```
It installs k3s, copies `k8s/`, applies it, waits for the rollout and lists pods.

## 6. Check the live system
* Site: `http://<server_ip>`
* Grafana: `http://<server_ip>:30300` (admin / Stockroom-Grafana-2026): dashboard *Stockroom overview*. Click around the site to see requests rise.
* Prometheus: `http://<server_ip>:30090` > Status > Targets (all UP).
* On the server (`ssh -i ~/.ssh/stockroom ubuntu@<server_ip>`): `sudo k3s kubectl get pods -A`.

Kubernetes demos for the report:
```bash
sudo k3s kubectl -n stockroom scale deployment backend --replicas=4
sudo k3s kubectl -n stockroom delete pod <one-backend-pod>       # self-healing
sudo k3s kubectl -n stockroom rollout history deployment/backend
sudo k3s kubectl -n stockroom rollout undo deployment/backend    # rollback
```

## 7. CD: automatic deployment
GitHub > Settings > Secrets > Actions: `EC2_HOST` = server IP, `EC2_SSH_KEY` = full contents of the private key file.
Now change a line (for example the header text in `frontend/index.html`) on a branch, merge to `main`:
CI passes, the images are pushed, `cd.yml` logs in over SSH and runs `kubectl set image` with a rolling update. Refresh the site.

## 8. Testing tools (Playwright)
`tests/e2e` runs in CI against the full stack. Locally: start compose, then
`pip install pytest-playwright ; playwright install chromium ; cd tests/e2e ; python -m pytest --headed`.

## 9. Evidence checklist for the report
1. Repo, branches, PR, Actions runs  2. Docker: `docker ps`, images  3. Pipeline green  4. SonarQube dashboard
5. Trivy tables  6. `terraform apply` output + EC2 console  7. `ansible-playbook` output  8. `kubectl get pods -A`, scaling, rollback
9. Playwright results  10. Grafana dashboard  11. Architecture diagram (README)

## Clean up
`cd terraform ; terraform destroy`
