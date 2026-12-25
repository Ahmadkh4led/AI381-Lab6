"""Contract tests for the provisioned Lab 6 Grafana dashboard."""
import json
import re
import textwrap
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CONFIGMAP = ROOT / "monitoring" / "llm-dashboard-configmap.yaml"


def load_dashboard():
    source = CONFIGMAP.read_text(encoding="utf-8")
    match = re.search(
        r"^  lab6-llm-dashboard\\.json: \\|\\n((?:^    .*\\n|^\\n)*)",
        source,
        flags=re.MULTILINE,
    )
    assert match, "Grafana dashboard JSON block is missing from the ConfigMap"
    return json.loads(textwrap.dedent(match.group(1)))


def test_grafana_dashboard_has_expected_identity_and_panels():
    dashboard = load_dashboard()
    assert dashboard["uid"] == "lab6-llm"
    assert dashboard["title"] == "AI381 Lab 6 - LLM Gateway"
    titles = {panel["title"] for panel in dashboard["panels"]}
    assert {
        "LLM Requests / sec",
        "Prompt Tokens / sec",
        "Generated Tokens / sec",
        "Request Latency p95",
        "Time to First Token p95",
        "Total Generated Tokens",
    } <= titles


def test_dashboard_queries_use_metrics_exported_by_gateway():
    dashboard = load_dashboard()
    expressions = [
        target["expr"]
        for panel in dashboard["panels"]
        for target in panel.get("targets", [])
    ]
    joined = "\\n".join(expressions)
    for metric in (
        "llm_requests_total",
        "llm_prompt_tokens_total",
        "llm_generation_tokens_total",
        "llm_request_latency_seconds_bucket",
        "llm_time_to_first_token_seconds_bucket",
    ):
        assert metric in joined, f"Dashboard is missing gateway metric: {metric}"


def test_dashboard_panels_have_unique_ids_and_prometheus_datasource():
    dashboard = load_dashboard()
    panels = dashboard["panels"]
    ids = [panel["id"] for panel in panels]
    assert len(ids) == len(set(ids))
    for panel in panels:
        assert panel["datasource"]["type"] == "prometheus"
        assert panel["targets"], f"Panel {panel['title']} has no Prometheus query"
