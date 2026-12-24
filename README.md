# AI381 Lab 6 — LLM and Agent Engineering

**Course:** AI381 — Machine Learning Operations  
**Instructor:** Dr. Tariq Al-Omari  
**University:** Jordan University of Science and Technology (JUST)  
**Semester:** Fall 2026/27

## Project overview

This repository extends the Lab 5 churn-prediction service with a CPU-served
large language model (LLM), a bilingual retrieval-augmented generation (RAG)
agent, MLflow tracing, automated evaluation, guardrails, and monitoring.

The local serving path uses **vLLM on CPU** with **Qwen3-0.6B** and its
OpenAI-compatible API. This project is proceeding without an Azure account.

> **Submission limitation:** The official Lab 6 brief asks for Azure Container
> Apps deployment, a public endpoint, and a cloud benchmark. The local-only
> alternative below does not satisfy those cloud-specific requirements. Confirm
> with the instructor whether this substitute is accepted.

## Architecture

```text
User question
    |
    v
Input guardrails -> bilingual RAG retrieval -> vLLM CPU
    |                       |
    |                       +-> optional Lab 5 /predict tool
    v
Answer + source references

MLflow traces: retrieval, agent, tool and LLM/token usage
Prometheus/Grafana: gateway request, token and latency metrics
```

## Implementation map

| Part | Local implementation | Main files |
|---|---|---|
| 1. LLM serving | vLLM CPU, Qwen3-0.6B; local TTFT and tokens/s at concurrency 1 and 4 | `llm/Dockerfile.vllm`, `llm/benchmark.py` |
| 2. Image packaging | Build and publish vLLM image to GHCR; run locally with 2 vCPU / 4 GiB limits | `.github/workflows/llm-image.yml` |
| 2. Cloud deployment | Not performed (Azure account unavailable) | `.github/workflows/llm-deploy.yml` retained as reference |
| 3. RAG agent | Bilingual retrieval and one `/predict` ML API tool | `llm/agent.py`, `llm/retrieval.py`, `llm/docs/` |
| 4. Tracing | Retrieval, LLM and tool spans; token counts where supported | `llm/agent.py` |
| 5. Evaluation | 24 golden questions in English and Arabic, exact match and LLM-as-judge | `llm/eval/` |
| 6. Guardrails | Input-length, PII and prompt-injection checks | `llm/guardrails.py`, `llm/tests/` |
| 7. Monitoring/cost | Token and latency panels; local measured cost estimate | `llm/gateway.py`, `monitoring/`, `COST.md` |

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt -r requirements-llm.txt
python -m pytest llm/tests -q
```

## Part 1 — Build and run vLLM on CPU

```bash
docker build -f llm/Dockerfile.vllm -t ai381-llm-vllm:local llm
docker run --rm --shm-size 1g -p 8010:8000 \
  -e VLLM_CPU_KVCACHE_SPACE=1 ai381-llm-vllm:local
```

In another terminal:

```bash
curl --fail --show-error http://localhost:8010/v1/models
curl --fail --show-error http://localhost:8010/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"Qwen/Qwen3-0.6B","messages":[{"role":"user","content":"Explain customer churn in one sentence."}],"max_tokens":64,"temperature":0}'
```

Benchmark concurrency 1 and 4:

```bash
python -m llm.benchmark --base-url http://localhost:8010/v1 \
  --model Qwen/Qwen3-0.6B --requests 4 --max-tokens 64
```

Record actual TTFT and aggregate output tokens/second in `COST.md`.

## Part 2 — Local-only image packaging substitute

The `llm-image` GitHub Actions workflow builds the vLLM CPU image and pushes
it to GHCR. It does not deploy to a cloud service. Run the image locally with
the target resource limits:

```bash
docker run --rm --cpus 2 --memory 4g --shm-size 1g \
  -p 8010:8000 -e VLLM_CPU_KVCACHE_SPACE=1 \
  ghcr.io/<owner>/ai381-lab6-vllm:<commit>
```

Repeat the benchmark against this constrained endpoint. This simulates the
target resource size; it is not a cloud benchmark, public endpoint, or Azure
deployment.

## Part 3 — RAG agent

Start the Lab 5 API at `http://localhost:8080`, then configure:

```bash
export LLM_BASE_URL=http://localhost:8010/v1
export LLM_MODEL=Qwen/Qwen3-0.6B
export CHURN_API_URL=http://localhost:8080
python -m llm.agent "How much does the Fiber 100 plan cost per month?"
```

Ask a customer-risk question to exercise `predict_churn`. The Lab 5 `/predict`
API must be running for that tool.

## Part 4 — MLflow tracing

```bash
export MLFLOW_TRACKING_URI=http://localhost:5000
python -m llm.agent "How much does the Fiber 100 plan cost?"
```

Inspect retrieval, agent, tool and LLM spans in MLflow. Token usage depends on
the installed MLflow/OpenAI integration and response metadata.

## Part 5 — Evaluation

The repository includes `llm/eval/golden.jsonl` with 24 English/Arabic
RAG/refusal questions. Review expected answers against the source documents,
start vLLM, and run:

```bash
python -m llm.eval.run_eval --golden llm/eval/golden.jsonl --threshold 0.7
```

GitHub Actions always runs unit tests. Live evaluation runs only if a reachable
`LLM_BASE_URL` secret is configured; a laptop localhost URL is not reachable
from GitHub-hosted runners.

## Part 6 — Guardrails

```bash
python -m pytest llm/tests/test_guardrails.py -q
```

The deterministic checks cover input length, common PII formats, and English
and Arabic prompt-injection patterns. They are a teaching baseline, not a
complete security boundary.

## Part 7 — Monitoring and cost

Run the gateway with `LLM_UPSTREAM=http://localhost:8010` and expose metrics
on port 8001. Configure Prometheus to scrape the gateway, verify token and
latency panels, and update `COST.md` with actual local measurements.

## Validation status

Do not claim cloud deployment, a public cloud endpoint, or cloud benchmarking.
Capture local API responses, benchmark output, evaluation report, MLflow trace
screenshots, guardrail tests, and monitoring evidence before submission.
