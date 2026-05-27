# rag-kb

A production-grade Retrieval-Augmented Generation (RAG) API deployed on Amazon EKS.

Documents (PDF or plain text) are ingested, chunked, embedded via [Voyage AI](https://www.voyageai.com/), and stored in [pgvector](https://github.com/pgvector/pgvector). Questions are answered by retrieving the most relevant chunks and passing them as grounded context to [Claude](https://www.anthropic.com/).

## Architecture

```
POST /ingest ──► chunker ──► Voyage AI (embed) ──► pgvector (HNSW)
POST /query  ──► Voyage AI (embed) ──► pgvector (ANN) ──► Claude (generate)
```

**Stack:** Python 3.12 · FastAPI · asyncpg · pgvector · Voyage AI · Anthropic Claude · Kubernetes / EKS · Helm · Terraform · GitHub Actions · Prometheus

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/ingest` | Upload PDF or `.txt`; chunks, embeds, stores in pgvector |
| `POST` | `/query` | Natural-language question → grounded Claude answer + sources |
| `GET` | `/healthz` | `{"status": "ok"}` |
| `GET` | `/metrics` | Prometheus metrics |

## Chunking & Embedding

- **Strategy:** Recursive character splitting — splits on `\n\n` → `\n` → `. ` → ` ` until pieces fit within 512 characters, then merges with a 50-character overlap to preserve cross-chunk context.
- **Model:** `voyage-3` — 1024-dimensional embeddings, separate `input_type` for documents vs queries.
- **Index:** HNSW (`m=16, ef_construction=64`) on cosine distance. Query-time recall tunable via `SET hnsw.ef_search`.

## Project Layout

```
.
├── app/                    # FastAPI application
│   ├── main.py             # App factory, lifespan, middleware
│   ├── config.py           # Pydantic settings (env-driven)
│   ├── metrics.py          # Prometheus counters/histograms
│   ├── api/routes/         # ingest.py · query.py · health.py
│   ├── core/               # chunker · embedder · retriever · generator
│   ├── db/                 # asyncpg pool · schema.sql (HNSW index)
│   ├── models/             # Pydantic request/response schemas
│   ├── tests/              # pytest (chunker unit tests, retriever mocks)
│   ├── Dockerfile
│   └── requirements.txt
├── helm/
│   ├── app/                # FastAPI Deployment, HPA, Ingress (ALB), ServiceMonitor, ExternalSecret
│   └── postgres/           # pgvector StatefulSet + EBS PVC
├── terraform/
│   ├── main.tf             # ECR repo, IAM policy, IRSA module
│   ├── backend.tf          # S3 remote state + DynamoDB locking
│   └── modules/irsa/       # Reusable IRSA role module (matches Stratus)
└── .github/workflows/
    ├── ci.yml              # lint (ruff/mypy) → test (pytest) → build → push to ECR
    └── cd.yml              # terraform apply → helm upgrade (triggered by CI success)
```

## Local Development

```bash
# Start pgvector locally
docker run -d -e POSTGRES_PASSWORD=rag_pass -e POSTGRES_USER=rag_user \
  -e POSTGRES_DB=rag_kb -p 5432:5432 pgvector/pgvector:pg16

# Copy and fill in API keys
cp .env.example .env

# Install deps and run
pip install -r app/requirements.txt
uvicorn app.main:app --reload --port 8080

# Run tests (no external deps needed)
pytest app/tests/ -v
```

## Kubernetes Deployment

```bash
# 1. Deploy pgvector StatefulSet
helm upgrade --install rag-kb-postgres helm/postgres/ \
  --namespace rag-kb --create-namespace \
  --set postgres.password=<SECRET>

# 2. Deploy the app (after terraform apply outputs ECR URL and IRSA role ARN)
helm upgrade --install rag-kb helm/app/ \
  --namespace rag-kb \
  --set image.repository=<ECR_URL>/rag-kb \
  --set image.tag=<GIT_SHA> \
  --set irsa.roleArn=<IRSA_ROLE_ARN>
```

## Terraform

Reuses the VPC and EKS cluster from [Stratus](https://github.com/fiazmushfeq/stratus) via remote state. Adds:
- ECR repository (`rag-kb`) with lifecycle policy
- IAM policy for Secrets Manager (`rag-kb/*`)
- IRSA role bound to the `rag-kb` Kubernetes ServiceAccount

```bash
cd terraform/
terraform init
terraform apply -var="stratus_state_bucket=<YOUR_BUCKET>"
```

## GitHub Actions Secrets Required

| Secret | Description |
|--------|-------------|
| `AWS_ROLE_ARN` | IAM role for CI/CD OIDC federation |
| `AWS_REGION` | e.g. `us-east-1` |
| `EKS_CLUSTER_NAME` | Cluster name from Stratus outputs |
| `STRATUS_STATE_BUCKET` | S3 bucket holding Stratus remote state |
| `POSTGRES_PASSWORD` | Postgres password passed to Helm |
| `IRSA_ROLE_ARN` | Output of `terraform apply` |
