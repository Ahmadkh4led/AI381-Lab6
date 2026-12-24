# AI381 Lab 6 — Start Here

This repository contains the Lab 5 churn-prediction stack and the Lab 6 LLM/agent work.

## Open in VS Code (WSL)

```bash
cd ~/AI381-Lab6/AI381-Lab6
code .
```

## Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt -r requirements-llm.txt
python -m pytest llm/tests -q
```

## Official Lab 6 implementation path

Use the current Lab 6 PDF on e-learning as the source of truth. This branch aligns
the project with its requirements:

1. Serve Qwen3-0.6B with vLLM on CPU and expose its OpenAI-compatible API.
2. Measure TTFT and generated tokens/second at concurrency 1 and 4.
3. Build the vLLM image and deploy to Azure Container Apps using GitHub Actions OIDC.
4. Build the bilingual RAG agent and connect its `predict_churn` tool to Lab 5 `/predict`.
5. Record retrieval, LLM and tool traces in MLflow.
6. Evaluate at least 20 golden questions, including at least 5 Arabic questions.
7. Apply input-length, PII and prompt-injection guardrails; add monitoring and update `COST.md`.

The legacy Ollama Docker files remain for reference only. They are not the primary
serving or deployment path for this PDF.

## Azure setup

Before running the deployment workflow:

- Create/configure an Azure for Students subscription and choose a permitted region.
- Configure a federated identity credential for GitHub Actions OIDC.
- Add repository secrets: `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`,
  and `AZURE_SUBSCRIPTION_ID`.
- Ensure the GHCR image package is public so Azure Container Apps can pull it.
- Review the budget alert and current regional pricing.

The target in the lab brief is 2 vCPU / 4 GiB with scale-to-zero. CPU inference
may be memory-sensitive at this size. A local success does not guarantee that
the Azure revision will start; capture the actual workflow and endpoint evidence.

## Golden evaluation set

`llm/eval/golden.jsonl` contains 24 bilingual RAG/refusal questions, including
Arabic questions. Review every expected answer against the source documents
before using the scores in the report. Tool questions should be exercised in a
separate local run with the Lab 5 API available.

## Safety

- Never commit `.env`, Azure credentials, access tokens, private keys, or Terraform state.
- Do not put real customer PII in the golden set, prompts, logs, or screenshots.
- Keep changes on the feature branch and merge only after review and successful checks.
