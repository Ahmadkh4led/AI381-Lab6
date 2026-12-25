# AI381 Lab 6 — Start Here

This repository extends the Lab 5 churn-prediction API with a local vLLM server, bilingual RAG agent, MLflow tracing, evaluation, guardrails, and monitoring.

## Important scope note

This working branch is being continued **without Azure**. The official Lab 6 brief asks for Azure Container Apps deployment, a public endpoint, and a cloud benchmark. These cloud-specific deliverables are not completed here. Do not claim that a local container or GHCR image is an Azure deployment. Confirm with the instructor whether this alternative is accepted.

## Open in VS Code (WSL)

```bash
cd ~/AI381-Lab6/AI381-Lab6
code .
```

## Python environment and tests

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt -r requirements-llm.txt
python -m pytest llm/tests -q
```

## Local implementation path

1. Serve Qwen3-0.6B with vLLM on CPU and expose its OpenAI-compatible API on host port 8010.
2. Measure TTFT and generated tokens/second at concurrency 1 and 4.
3. Optionally build and publish the vLLM image to GHCR. This does not create a cloud service.
4. Run the bilingual RAG agent and connect its `predict_churn` tool to the Lab 5 `/predict` endpoint.
5. Record retrieval, LLM, and tool traces in MLflow.
6. Evaluate the bilingual golden set after reviewing its expected answers against the source documents.
7. Apply input-length, PII, and prompt-injection guardrails; scrape gateway metrics into Prometheus/Grafana; update `COST.md` with actual measurements.

## Start vLLM locally

```bash
docker build -f llm/Dockerfile.vllm -t ai381-llm-vllm:local llm
docker run --rm --shm-size 1g -p 8010:8000 \
  -e VLLM_CPU_KVCACHE_SPACE=1 ai381-llm-vllm:local
```

In another terminal, verify the server:

```bash
curl --fail --show-error http://localhost:8010/v1/models
```

## Start the metrics gateway

The gateway listens on port 8001 and forwards requests to vLLM on port 8010:

```bash
LLM_UPSTREAM=http://localhost:8010 GATEWAY_PORT=8001 python -m llm.gateway
```

Verify its health and metrics endpoints:

```bash
curl --fail --show-error http://localhost:8001/health
curl --fail --show-error http://localhost:8001/metrics
```

Use the gateway URL for the agent and benchmark when collecting gateway metrics:

```bash
export LLM_BASE_URL=http://localhost:8001/v1
export LLM_MODEL=Qwen/Qwen3-0.6B
export CHURN_API_URL=http://localhost:8080
python -m llm.agent "How much does the Fiber 100 plan cost per month?"
```

The Lab 5 API must be available at `http://localhost:8080` for the churn tool. If you want to test vLLM directly without the gateway, set `LLM_BASE_URL=http://localhost:8010/v1`; those requests will not appear in gateway metrics.

## Benchmark

```bash
python -m llm.benchmark --base-url http://localhost:8001/v1 \
  --model Qwen/Qwen3-0.6B --requests 4 --max-tokens 64
```

The benchmark runs concurrency 1 and 4. Record the actual output in `COST.md`. Do not use local measurements as cloud benchmark results.

## MLflow tracing

Start the MLflow service from the repository's compose file:

```bash
docker compose up -d mlflow
export MLFLOW_TRACKING_URI=http://localhost:5000
python -m llm.agent "How much does the Fiber 100 plan cost?"
```

Inspect the trace in the MLflow UI at `http://localhost:5000`. Verify that the retrieval, agent, tool (when invoked), and LLM spans are present. Token counts depend on the installed MLflow/OpenAI integration and response metadata.

## Evaluation

Review every expected answer in `llm/eval/golden.jsonl` against the actual documents in `llm/docs/`. Then start vLLM, the gateway, and Lab 5 API if running tool questions:

```bash
python -m llm.eval.run_eval --golden llm/eval/golden.jsonl --threshold 0.7
```

GitHub Actions always runs the unit tests. Live evaluation in GitHub-hosted runners only runs when a reachable `LLM_BASE_URL` secret is configured; a laptop localhost URL is not reachable from GitHub-hosted runners.

## Guardrails

```bash
python -m pytest llm/tests/test_guardrails.py -q
```

The deterministic checks cover input length, common PII formats, and English/Arabic prompt-injection patterns. They are a teaching baseline, not a complete security boundary.

## Monitoring

Configure Prometheus to scrape `host.minikube.internal:8001/metrics` using `monitoring/values-llm.yaml`. Keep the gateway running while verifying the token and latency panels in Grafana.

## Safety and submission evidence

- Never commit `.env`, Azure credentials, access tokens, private keys, Terraform state, or real customer PII.
- Capture local API responses, laptop benchmark output, evaluation report, MLflow trace screenshots, guardrail test output, and monitoring panels. The GitHub-hosted benchmark artifact is supporting CI evidence only; it is not a laptop or Azure benchmark.
- Keep changes on the feature branch. Do not merge until the implementation and submission scope have been reviewed.
