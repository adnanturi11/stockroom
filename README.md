# Stockroom: a three-tier DevOps demo

| Tier | Technology | Folder |
|---|---|---|
| 1 Presentation | HTML/JS served by Nginx | `frontend/` |
| 2 Application | Python Flask REST API (+ `/metrics`, `/healthz`) | `backend/` |
| 3 Data | PostgreSQL | `k8s/10-database.yaml`, `docker-compose.yml` |

DevOps toolchain

```
GitHub ──push──> GitHub Actions ──> pytest · SonarQube · Trivy · Playwright ──> Docker images (ghcr.io)
                                                                                    │ CD (ssh + kubectl set image)
Terraform ──> AWS EC2 ──Ansible──> k3s (Kubernetes) ──> frontend x2 · backend x2 · postgres
                                       └── Prometheus + Grafana (+ node-exporter)
```

Run locally: `docker compose up --build` then open http://localhost:8080
Run unit tests: `cd backend && pip install -r requirements-dev.txt && python -m pytest`
Run UI tests (stack running): `pip install pytest-playwright && playwright install chromium && cd tests/e2e && python -m pytest`

Full step-by-step instructions: see `GUIDE.md`.
