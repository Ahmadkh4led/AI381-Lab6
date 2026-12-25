# Lab 6 Grafana dashboard

The Lab 6 gateway exports Prometheus metrics at `http://<gateway-host>:8001/metrics`.
The provisioned dashboard is stored in `monitoring/llm-dashboard-configmap.yaml`.

## Install / update

With the kube-prometheus-stack release already installed in the `monitoring` namespace:

```bash
helm upgrade monitoring prometheus-community/kube-prometheus-stack \
  -n monitoring \
  -f monitoring/values.yaml \
  -f monitoring/values-llm.yaml \
  --wait
kubectl apply -f monitoring/llm-dashboard-configmap.yaml
```

The Prometheus scrape target is `host.minikube.internal:8001`. The gateway must be running and reachable from Minikube before metrics appear. Check Prometheus **Status → Targets** and confirm the `llm-gateway` target is **UP**.

Open Grafana and select **AI381 Lab 6 - LLM Gateway**. The dashboard panels show request rate, prompt-token rate, generated-token rate, p95 request latency, p95 time-to-first-token, and total generated tokens.

## Metric semantics

- `llm_requests_total`: requests counted by the gateway, labeled by model and status.
- `llm_prompt_tokens_total` / `llm_generation_tokens_total`: token counts reported by the upstream OpenAI-compatible server in its `usage` payload.
- `llm_request_latency_seconds`: end-to-end gateway request duration histogram.
- `llm_time_to_first_token_seconds`: time until the first non-empty streamed content chunk. This is populated for streaming requests only.

Token panels can remain empty if the upstream server does not return usage data. TTFT can remain empty for non-streaming requests. Empty panels are not evidence of zero latency or zero token use.

## Automated validation

`python -m pytest llm/tests/test_monitoring_dashboard.py -q` validates the provisioned dashboard JSON, required panel names, Prometheus metric names, unique panel IDs, and data-source declarations. This is a configuration test; it does not replace a live Prometheus scrape or a Grafana screenshot.
