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
OpenAI-compatible API. Azure deployment is prepared as a manual, confirmation-gated
workflow; no Azure resources are created automatically.

> **Deployment safety:** `.github/workflows/llm-deploy.yml` runs only when manually
> dispatched and `confirm_deploy` is explicitly checked. Before enabling it, configure
> Azure OIDC secrets, a federated credential, verify region/quotas/pricing, and confirm
> the model fits 2 vCPU / 4 GiB. No Azure deployment or cloud benchmark is claimed until
> the workflow completes successfully and the public endpoint is verified.

## Architecture

```text
User question
    |
    v
Input guardrails -> bilingual RAG retrieval -> LLM gateway :8001 -> vLLM :8010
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
| 2. Image packaging | Build and publish vLLM image to GHCR; optional local run with 2 vCPU / 4 GiB limits | `.github/workflows/llm-image.yml` |
| 2. Cloud deployment | Not performed yet; manual Azure workflow prepared but not executed | `.github/workflows/llm-deploy.yml` |
| 3. RAG agent | Bilingual retrieval and one `/predict` ML API tool | `llm/agent.py`, `llm/retrieval.py`, `llm/docs/` |
| 4. Tracing | Retrieval, LLM and tool spans; token counts where supported | `llm/agent.py` |
| 5. Evaluation | 24 bilingual RAG/refusal questions, exact match and LLM-as-judge | `llm/eval/` |
| 6. Guardrails | Input-length, PII and prompt-injection checks | `llm/guardrails.py`, `llm/tests/` |
| 7. Monitoring/cost | Gateway token and latency metrics; actual local measurements pending | `llm/gateway.py`, `monitoring/`, `COST.md` |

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
```

## Gateway, agent and tool

Start the gateway in a separate terminal; it forwards port 8001 to the vLLM
server on port 8010 and exposes Prometheus metrics:

```bash
LLM_UPSTREAM=http://localhost:8010 GATEWAY_PORT=8001 python -m llm.gateway
```

Start the Lab 5 API at `http://localhost:8080`, then run:

```bash
export LLM_BASE_URL=http://localhost:8001/v1
export LLM_MODEL=Qwen/Qwen3-0.6B
export CHURN_API_URL=http://localhost:8080
python -m llm.agent "How much does the Fiber 100 plan cost per month?"
```

Ask a customer-risk question to exercise `predict_churn`. The Lab 5
`/predict` API must be running for that tool. If calling vLLM directly,
set `LLM_BASE_URL=http://localhost:8010/v1`; direct requests bypass gateway
metrics.

## Benchmark

```bash
python -m llm.benchmark --base-url http://localhost:8001/v1 \
  --model Qwen/Qwen3-0.6B --requests 4 --max-tokens 64
```

This measures concurrency 1 and 4. Record actual TTFT and aggregate output
tokens/second in `COST.md`. No measurements are pre-filled.

## Part 2 — Image packaging and Azure deployment

The `llm-image` GitHub Actions workflow builds the vLLM CPU image and pushes
it to GHCR; this is image packaging, not cloud deployment. The separate
`.github/workflows/llm-deploy.yml` is prepared for manual Azure deployment and
requires an explicit `confirm_deploy=true` input plus Azure OIDC secrets. It has
not been executed. Do not enable deployment until pricing, region availability,
quotas, and memory feasibility are checked. Optionally run the image locally
with target-like resource limits:

```bash
docker run --rm --cpus 2 --memory 4g --shm-size 1g \
  -p 8010:8000 -e VLLM_CPU_KVCACHE_SPACE=1 \
  ghcr.io/<owner>/ai381-lab6-vllm:<commit>
```

This is a constrained local experiment, not an Azure deployment, public cloud
endpoint, or cloud benchmark.

## Part 3 — RAG agent and Part 4 — MLflow tracing

Start MLflow:

```bash
docker compose up -d mlflow
export MLFLOW_TRACKING_URI=http://localhost:5000
python -m llm.agent "How much does the Fiber 100 plan cost?"
```

Inspect retrieval, agent, tool (when invoked), and LLM spans in MLflow at
`http://localhost:5000`. Token usage depends on the installed integration
and response metadata.

## Part 5 — Evaluation

The repository includes `llm/eval/golden.jsonl` with 24 English/Arabic
RAG/refusal questions. Review expected answers against the source documents
before treating scores as evidence. Start vLLM and the gateway, then run:

```bash
python -m llm.eval.run_eval --golden llm/eval/golden.jsonl --threshold 0.7
```

GitHub Actions always runs unit tests. The separate `live-vLLM` job builds and
starts the real vLLM CPU container on a GitHub-hosted runner, exercises a chat
completion and the gateway, runs the RAG/refusal golden set, and saves an
evaluation report and MLflow evidence as a workflow artifact. The optional
`LLM_BASE_URL` secret in the `eval` job is only for testing an externally
reachable endpoint; a laptop localhost URL is not reachable from GitHub-hosted
runners.

## Part 6 — Guardrails

```bash
python -m pytest llm/tests/test_guardrails.py -q
```

The deterministic checks cover input length, common PII formats, and English
and Arabic prompt-injection patterns. They are a teaching baseline, not a
complete security boundary.

## Part 7 — Monitoring and cost

Keep the gateway running on port 8001. Configure Prometheus to scrape
`host.minikube.internal:8001/metrics` using `monitoring/values-llm.yaml`.
Install the auto-provisioned dashboard ConfigMap into the monitoring namespace:

```bash
kubectl apply -f monitoring/llm-dashboard-configmap.yaml
```

The dashboard contains request rate, prompt/generated token rate, p95 request
latency, p95 time-to-first-token, and total generated tokens. The Grafana
sidecar in `monitoring/values.yaml` discovers ConfigMaps labelled
`grafana_dashboard: "1"`. Verify the panels after Prometheus has scraped the
gateway. Unit tests validate the gateway metric exposition; the live CI job
also exercises the gateway. Update `COST.md` only with actual measurements
and a transparent calculation.

The live GitHub Actions job starts an ephemeral MLflow tracking server and
runs the live RAG/refusal evaluation with `MLFLOW_TRACKING_URI` configured.
Its downloadable artifact includes the evaluation report, benchmark output,
gateway metrics, and MLflow backend files as CI evidence. The workflow also
calls `predict_churn` against a small HTTP mock that validates the Lab 5
request/response contract and creates a real MLflow TOOL span. This verifies
the agent-to-tool integration and trace instrumentation, but it is **not**
proof of connectivity to your actual Lab 5 deployment. A real Lab 5
`/predict` smoke test and screenshots from a persistent personal
MLflow/Grafana deployment are still required for final submission evidence.

## Validation status

Do not claim cloud deployment, a public cloud endpoint, or cloud benchmarking.
Capture local API responses, benchmark output, evaluation report, MLflow trace
screenshots, guardrail tests, and monitoring evidence before submission.
