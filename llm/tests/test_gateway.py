from llm import gateway


def test_gateway_exports_request_token_latency_and_ttft_metrics():
    labels = {"model": "test-model", "status": "ok"}
    gateway.inc("llm_requests_total", labels)
    gateway.inc("llm_prompt_tokens_total", {"model": "test-model"}, 12)
    gateway.inc("llm_generation_tokens_total", {"model": "test-model"}, 7)
    gateway.observe("llm_request_latency_seconds", {"model": "test-model"}, 0.42)
    gateway.observe("llm_time_to_first_token_seconds", {"model": "test-model"}, 0.11)

    output = gateway.render_metrics()
    assert 'llm_requests_total{model="test-model",status="ok"}' in output
    assert 'llm_prompt_tokens_total{model="test-model"} 12.0' in output
    assert 'llm_generation_tokens_total{model="test-model"} 7.0' in output
    assert 'llm_request_latency_seconds_count{model="test-model"} 1' in output
    assert 'llm_time_to_first_token_seconds_count{model="test-model"} 1' in output
