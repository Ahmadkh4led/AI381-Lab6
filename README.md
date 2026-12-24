# AI381 Lab 6 — LLM and Agent Engineering

**Course:** AI381 — Machine Learning Operations  
**Instructor:** Dr. Tariq Al-Omari  
**University:** Jordan University of Science and Technology (JUST)  
**Semester:** Fall 2026/27

## Project overview

This repository extends the Lab 5 churn-prediction service with a CPU-served
large language model (LLM), a bilingual retrieval-augmented generation (RAG)
agent, MLflow tracing, automated evaluation, guardrails, and monitoring.

The Lab 6 serving path is **vLLM on CPU** with **Qwen3-0.6B** and its
OpenAI-compatible API. Ollama files remain in the repository as legacy
starter material; they are not the primary path described here.

## Architecture

```text
User question
    |
    v
Input guardrails (length, PII, prompt injection)
    |
    v
RAG agent <---- TF-IDF retrieval <---- English/Arabic documents
    |
    +---- optional predict_churn tool ----> Lab 5 /predict API
    |
    v
vLLM CPU (Qwen3-0.6B, OpenAI-compatible API)
    |
    v
Answer + source references

MLflow traces: retrieval, agent, tool and LLM/token usage
Prometheus/Grafana: gateway request, token and latency metrics
```

## Lab requirements and implementation map

| Part | Required outcome | Main files |
|---|---|---|
| 1. LLM serving | vLLM CPU, Qwen3-0.6B, OpenAI-compatible API; TTFT and tokens/s at concurrency 1 and 4 | `llm/Dockerfile.vllm`, `llm/benchmark.py` |
| 2. Cloud | Container image, GitHub Actions OIDC deployment to Azure Container Apps (2 vCPU, 4 GiB, scale-to-zero), cloud benchmark and cost/token | `.github/workflows/llm-deploy.yml`, `COST.md` |
| 3. RAG agent | Bilingual retrieval and one `/predict` ML API tool | `llm/agent.py`, `llm/retrieval.py`, `llm/docs/` |
| 4. Tracing | Retrieval, LLM and tool spans; token counts | `llm/agent.py`, MLflow configuration |
| 5. Evaluation | Golden set with at least 20 questions (at least 5 Arabic), exact match and LLM-as-judge, CI threshold | `llm/eval/`, `.github/workflows/llm-eval.yml` |
| 6. Guardrails | Input-length and PII checks; prompt-injection rejection and tests | `llm/guardrails.py`, `llm/tests/` |
| 7. Monitoring/cost | Token and latency panels; updated cost analysis | `llm/gateway.py`, `monitoring/`, `COST.md` |

## Repository layout

- `src/`, `tests/`, `data/`: Lab 5 churn model and API.
- `llm/`: vLLM image, benchmark, gateway, RAG agent, retrieval and guardrails.
- `llm/docs/`: English and Arabic knowledge-base documents.
- `llm/eval/`: golden question set and evaluation runner.
- `.github/workflows/`: CI, deployment and evaluation automation.
- `deploy/`, `monitoring/`: Kubernetes and Prometheus/Grafana configuration.
- `COST.md`: measured performance and cost calculations.

## Local setup

Run these commands from the repository root in WSL:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt -r requirements-llm.txt
python -m pytest llm/tests -q
```

## Part 1 — Build and run vLLM on CPU

The model is downloaded into the image at build time. The first build can take
some time and the image requires several gigabytes of disk space.

```bash
docker build -f llm/Dockerfile.vllm -t ai381-llm-vllm:local llm
docker run --rm --shm-size 1g -p 8010:8000 \
  -e VLLM_CPU_KVCACHE_SPACE=1 \
  ai381-llm-vllm:local
```

In a second terminal, check the API:

```bash
curl --fail --show-error http://localhost:8010/v1/models
```

Then generate a real completion:

```bash
curl --fail --show-error http://localhost:8010/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "Qwen/Qwen3-0.6B",
    "messages": [{"role": "user", "content": "Explain customer churn in one sentence."}],
    "max_tokens": 64,
    "temperature": 0
  }'
```

Run the benchmark against the direct vLLM endpoint:

```bash
python -m llm.benchmark --base-url http://localhost:8010/v1 \
  --model Qwen/Qwen3-0.6B --requests 4 --max-tokens 64
```

The benchmark records TTFT and aggregate generated tokens per second at
concurrency 1 and 4. Save the measured output in `COST.md`; do not invent
benchmark values.

## Part 3 — RAG agent

Start the Lab 5 API and make it reachable at `http://localhost:8080`
(for example, with the Lab 5 port-forward command). Configure the LLM endpoint:

```bash
export LLM_BASE_URL=http://localhost:8010/v1
export LLM_MODEL=Qwen/Qwen3-0.6B
export CHURN_API_URL=http://localhost:8080
python -m llm.agent "How much does the Fiber 100 plan cost per month?"
```

Ask a customer-risk question to exercise the `predict_churn` tool. The tool
requires the Lab 5 `/predict` API to be available.

## Part 4 — MLflow tracing

Set `MLFLOW_TRACKING_URI` to the tracking server, then run the agent:

```bash
export MLFLOW_TRACKING_URI=http://localhost:5000
python -m llm.agent "How much does the Fiber 100 plan cost?"
```

Inspect the resulting traces in the MLflow UI. LLM autologging records token
usage when the installed MLflow/OpenAI integration supports the response.

## Part 5 — Evaluation

Create `llm/eval/golden.jsonl` from the documented example format. It must
contain at least 20 questions, including at least 5 Arabic questions. Run:

```bash
python -m llm.eval.run_eval --golden llm/eval/golden.jsonl --threshold 0.7
```

The evaluation exits non-zero when the exact-match rate or judge score is
below the threshold. Tool questions require the Lab 5 API to be reachable.

## Part 6 — Guardrails

Guardrails reject oversized input, common PII patterns, and prompt-injection
attempts before the question reaches the model. Run their tests with:

```bash
python -m pytest llm/tests/test_guardrails.py -q
```

These deterministic patterns are a teaching safeguard, not a guarantee that
all personal data or adversarial prompts can be detected.

## Part 7 — Monitoring and cost

Run the LLM gateway with `LLM_UPSTREAM=http://localhost:8010` if you need
the gateway metrics endpoint. Prometheus can scrape the gateway on port 8001.
Update `COST.md` with actual laptop/cloud benchmark measurements and the
current Azure pricing for the selected region.

## Azure deployment prerequisites

The Azure workflow requires an Azure for Students subscription and GitHub
repository secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, and
`AZURE_SUBSCRIPTION_ID`, configured for federated OIDC trust. The GHCR
package must be pullable by Azure Container Apps. Do not commit credentials.

The target size in the lab brief is 2 vCPU / 4 GiB with scale-to-zero. CPU
inference can be memory-sensitive at this size; the workflow and deployment
must be validated against the actual subscription and region. A successful
local run does not prove that the cloud deployment succeeded.

## Validation status

Record results only after running the corresponding check. Do not mark Azure
deployment, cloud benchmarking, MLflow traces, or evaluation as complete until
the evidence exists (workflow run, endpoint response, trace, and report).
