# Bedrock Prompt Cache Demo ⚡

A minimal, runnable demo that shows exactly how Amazon Bedrock prompt caching works and
how much money it saves — in real time, call by call.

---

## 1. What is prompt caching?

Prompt caching lets you mark a large, static part of your prompt (e.g., a system prompt
or reference document) so Bedrock stores it between calls. On the first request Bedrock
processes and saves that block; every subsequent request reuses it from cache instead of
re-processing it — cutting latency and cost dramatically.

---

## 2. Why does it matter?

A 2,800-token system prompt sent with every request costs:

| Scenario           | 10 calls — input cost | Notes                              |
|--------------------|----------------------|------------------------------------|
| No caching         | $0.0840              | 2,800 tokens × $0.003/1K × 10     |
| With caching       | $0.0081              | 1 write ($0.00375/1K) + 9 reads ($0.0003/1K) |
| **Savings**        | **~90%**             | Savings compound with every additional call |

The more often you reuse the same system prompt, the greater the savings.

---

## 3. How this demo works

```
┌─────────────────────────────────────────────────────────────┐
│                        Your App                             │
│                                                             │
│  ┌──────────────────────┐    ┌────────────────────────────┐ │
│  │   System Prompt      │    │      User Question         │ │
│  │   (~2,800 tokens)    │    │      (~50 tokens)          │ │
│  │                      │    │                            │ │
│  │  cache_control:      │    │  Billed at full price      │ │
│  │  { type: ephemeral } │    │  every call                │ │
│  └──────────┬───────────┘    └───────────┬────────────────┘ │
│             │                            │                  │
└─────────────┼────────────────────────────┼──────────────────┘
              │                            │
              ▼                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    Amazon Bedrock                           │
│                                                             │
│   FIRST CALL:                                               │
│   ├─ Processes system prompt → writes to cache             │
│   └─ cache_creation_input_tokens > 0                       │
│                                                             │
│   SUBSEQUENT CALLS:                                         │
│   ├─ System prompt served from cache (90% cheaper)         │
│   └─ cache_read_input_tokens > 0                           │
└─────────────────────────────────────────────────────────────┘
```

The Streamlit UI shows you the exact token counts for each category on every call —
so you can see the cache miss (first call) and cache hits (subsequent calls) live.

---

## 4. Prerequisites

- **AWS account** with Amazon Bedrock enabled
- **Model access enabled** for `Claude 3.5 Sonnet v2` in the Bedrock console
  (Console → Bedrock → Model access → Manage model access)
- **Python 3.11+**
- **AWS credentials** configured (via environment variables or `~/.aws/credentials`)

---

## 5. Local setup

```bash
# 1. Clone the repo
git clone https://github.com/your-org/bedrock-prompt-cache-demo.git
cd bedrock-prompt-cache-demo

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure credentials
cp .env.example .env
# Edit .env and fill in your AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY

# 4. Run the demo
PYTHONPATH=. streamlit run app/main.py

# With a named AWS profile instead of env-var credentials:
# AWS_PROFILE=my-profile PYTHONPATH=. streamlit run app/main.py
```

Open http://localhost:8501, type any question, and click **Send**.

- **First call** → you'll see `Cache write tokens > 0` and `Cache read = 0`
- **Second call** → you'll see `Cache read tokens > 0` and `Cache write = 0`

The sidebar accumulates total cache reads and estimated USD saved across your session.

---

## 6. Run with Docker (local)

No Python or venv setup needed — your host credentials are mounted read-only.

```bash
# Build the image
docker build -t bedrock-prompt-cache-demo .

# Run — mounts ~/.aws so the container can call Bedrock
AWS_PROFILE=my-profile docker compose up
```

Open http://localhost:8501. The container has no credentials baked in — it reads
them from your host's `~/.aws` directory via the volume mount in `docker-compose.yml`.

---

## 7. Deploy to AWS with ECS Fargate

The container runs on Fargate with an IAM task role — **no credentials, no .env,
no secrets manager**. The instance metadata service hands the role to boto3 automatically.

```
┌─────────────────────────────────────────────────────────────┐
│  Your laptop                                                │
│  docker build → docker push → ECR                          │
└───────────────────────────┬─────────────────────────────────┘
                            │ image pull
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  ECS Fargate task                                           │
│  ├─ Streamlit on :8501 (public IP)                         │
│  ├─ task role → bedrock:InvokeModel (no static keys)       │
│  └─ logs → CloudWatch /ecs/bedrock-prompt-cache-demo       │
└─────────────────────────────────────────────────────────────┘
```

### Step 1 — provision infrastructure

```bash
cd terraform
terraform init
terraform apply          # creates ECR repo, ECS cluster, task def, service, IAM roles
```

### Step 2 — build and push the image

```bash
# Get the ECR URL from Terraform output
ECR_URL=$(terraform output -raw ecr_repository_url)
AWS_REGION=us-east-1   # or your region

# Authenticate Docker to ECR
aws ecr get-login-password --region $AWS_REGION | \
  docker login --username AWS --password-stdin $ECR_URL

# Build, tag, push
docker build -t $ECR_URL:latest .
docker push $ECR_URL:latest
```

### Step 3 — force a new deployment

```bash
aws ecs update-service \
  --cluster bedrock-prompt-cache-demo \
  --service bedrock-prompt-cache-demo \
  --force-new-deployment \
  --region $AWS_REGION
```

### Step 4 — find the public IP

```bash
# The helper command is in Terraform output:
terraform output get_task_ip_command
# Copy-paste and run it — prints the task's public IP
```

Open `http://<task-ip>:8501` in your browser.

> **Note:** For production, put an ALB in front (HTTPS + stable hostname).
> For a demo the direct task IP is fine.

---

## 7. Example output

```
┌─────────────────────────────────────────────────────────────────┐
│  FIRST CALL (cache miss)                                        │
│  Input: 14 tokens | Cache write: 2,812 tokens | Cache read: 0  │
│  📝 Cache written — next call reads from cache                  │
├─────────────────────────────────────────────────────────────────┤
│  SECOND CALL (cache hit)                                        │
│  Input: 18 tokens | Cache write: 0 | Cache read: 2,812 tokens  │
│  💰 Saved $0.000759 (89.7% cheaper than without caching)        │
└─────────────────────────────────────────────────────────────────┘
```

---

## 8. Project structure

```
bedrock-prompt-cache-demo/
├── app/
│   ├── __init__.py      # makes app/ a package
│   ├── main.py          # Streamlit UI
│   ├── chain.py         # boto3 Bedrock call with cache_control
│   ├── config.py        # model ID, region, pricing constants
│   └── utils.py         # cost calculator and token formatter
├── data/
│   └── system_prompt.txt  # ~3,350-token static prompt (the cached block)
├── terraform/
│   ├── main.tf          # ECR + ECS cluster + Fargate service + IAM roles
│   ├── variables.tf     # region and project name
│   └── outputs.tf       # ECR URL, cluster/service names, helper commands
├── Dockerfile           # python:3.11-slim, PYTHONPATH=/app, port 8501
├── docker-compose.yml   # local run — mounts ~/.aws for credentials
├── .dockerignore
├── .env.example         # credential template — never commit .env
├── requirements.txt
└── README.md
```

---

## License

MIT — use freely, contributions welcome.
