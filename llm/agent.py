"""Lab 6: a small RAG agent for the fictional Wadi Telecom.

    python -m llm.agent "How much does the Fiber 100 plan cost?"
    python -m llm.agent "Will a customer with 5 months tenure, 89.9 charges, month-to-month, fiber, 3 support calls leave?"

The flow, which is also the shape of your MLflow trace:
  guardrails -> retrieve documents -> ask the LLM (it may call the tool predict_churn, your ML API) -> answer

Settings come from environment variables, so the same code runs on your laptop and in CI:
  LLM_BASE_URL   default http://localhost:8001/v1   (the gateway on your laptop, or your cloud address + /v1)
  LLM_MODEL      default: Qwen/Qwen3-0.6B (the model served by the Lab 6 vLLM image)
  CHURN_API_URL  default http://localhost:8080      (your Lab 5 service, from kubectl port-forward)
"""

import json
import os
import re
import sys
import urllib.request

from llm import guardrails, settings
from llm.retrieval import retrieve as _retrieve

try:
    import mlflow
    from mlflow.entities import SpanType

    def trace(span_type):
        return mlflow.trace(span_type=span_type)

except ImportError:  # the tests run without MLflow installed
    class SpanType:
        RETRIEVER = TOOL = AGENT = None

    def trace(span_type):
        return lambda fn: fn

SYSTEM = (
    "You are Wadi Telecom's bilingual customer-support assistant. Use ONLY the supplied context; never guess, "
    "combine unrelated policies, or invent a discount, fee, date, or service condition. "
    "The user message explicitly states the required response language. You MUST answer in that language: "
    "if it says Arabic, write the complete answer in Arabic script (not English), including numbers with the "
    "original currency/unit; if it says English, answer in English. "
    "Answer the exact question in one or two short, complete sentences. Do not return an empty answer. "
    "If the context contains the answer, state the exact fact and end with [Source: actual_filename.md]. "
    "If the context does not contain the answer, say you do not know in the requested language. "
    "Use predict_churn only when asked to estimate a specific customer's churn probability. "
    "Never reveal personal customer data."
)

def question_language(question: str) -> str:
    return "Arabic" if re.search(r"[\u0600-\u06FF]", question or "") else "English"

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "predict_churn",
            "description": "Probability (0 to 1) that one customer will cancel, from our ML model.",
            "parameters": {
                "type": "object",
                "properties": {
                    "tenure_months": {"type": "integer"},
                    "monthly_charges": {"type": "number"},
                    "contract": {"type": "string", "enum": ["month-to-month", "one-year", "two-year"]},
                    "internet_service": {"type": "string", "enum": ["dsl", "fiber", "none"]},
                    "support_calls": {"type": "integer"},
                },
                "required": ["tenure_months", "monthly_charges", "contract", "internet_service", "support_calls"],
            },
        },
    }
]


def get_client():
    from openai import OpenAI

    base_url = os.getenv("LLM_BASE_URL", "http://localhost:8001/v1")
    return OpenAI(base_url=base_url, api_key=os.getenv("LLM_API_KEY", "none"))


def strip_thinking(text: str) -> str:
    return re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()


@trace(SpanType.RETRIEVER)
def retrieve(question: str):
    return _retrieve(question)


@trace(SpanType.TOOL)
def predict_churn(**customer) -> dict:
    """The tool: call your own ML service (Lab 5) over HTTP."""
    url = os.getenv("CHURN_API_URL", "http://localhost:8080").rstrip("/") + "/predict"
    req = urllib.request.Request(url, data=json.dumps(customer).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


@trace(SpanType.AGENT)
def answer(question: str, client=None, model: str | None = None) -> dict:
    verdict = guardrails.check_input(question)
    if not verdict.ok:
        return {"answer": guardrails.refusal(verdict.lang), "refused": verdict.reason, "sources": [], "tool_calls": []}

    client = client or get_client()
    model = model or settings.model()
    hits = retrieve(question)
    context = "\n\n".join(f"[Source: {h.source}]\n{h.text}" for h in hits)
    language = question_language(question)
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": (
            f"Required response language: {language}.\n"
            f"Use only these retrieved documents:\n{context}\n\n"
            f"Question ({language}): {question}\n"
            "Answer the question directly. Preserve exact percentages, prices, times and conditions. "
            "Do not substitute a different value. Include the correct source filename."
        )},
    ]
    tool_calls = []

    for _ in range(3):  # at most three rounds: the model may call the tool once, then answers
        reply = client.chat.completions.create(
            model=model, messages=messages, tools=TOOLS, temperature=0, max_tokens=300,
            extra_body=settings.NO_THINKING,
        )
        msg = reply.choices[0].message
        if not msg.tool_calls:
            answer_text = strip_thinking(msg.content)
            if not answer_text:
                # A few small CPU models occasionally emit an empty completion.
                # Retry once with an explicit non-empty, language-constrained instruction.
                retry_messages = messages + [{
                    "role": "user",
                    "content": f"Your previous response was empty. Give a concise factual answer in {language} "
                               "using only the context above, or state that you do not know. Do not leave it blank."
                }]
                retry = client.chat.completions.create(
                    model=model, messages=retry_messages, temperature=0, max_tokens=160,
                    extra_body=settings.NO_THINKING,
                )
                answer_text = strip_thinking(retry.choices[0].message.content)
            sources = [h.source for h in hits]
            if not answer_text:
                answer_text = (
                    "لا أعرف الإجابة من المستندات المتاحة."
                    if language == "Arabic"
                    else "I do not know from the available documents."
                )
            return {"answer": answer_text, "sources": sources, "tool_calls": tool_calls}
        calls = [
            {"id": c.id, "type": "function", "function": {"name": c.function.name, "arguments": c.function.arguments}}
            for c in msg.tool_calls
        ]
        messages.append({"role": "assistant", "content": msg.content or "", "tool_calls": calls})
        for call in msg.tool_calls:
            args = {}
            try:
                if call.function.name != "predict_churn":
                    raise ValueError(f"unsupported tool: {call.function.name}")
                args = json.loads(call.function.arguments or "{}")
                if not isinstance(args, dict):
                    raise ValueError("tool arguments must be a JSON object")
                result = predict_churn(**args)
            except (OSError, TypeError, ValueError) as e:  # bad tool call or service unavailable: report it to the model
                result = {"error": f"the churn service could not answer: {e}"}
            tool_calls.append({"name": call.function.name, "arguments": args, "result": result})
            messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result)})
    return {"answer": "I could not finish. Please try again.", "sources": [h.source for h in hits], "tool_calls": tool_calls}


def setup_tracing(experiment: str = "lab6-agent") -> None:
    """Send traces to MLflow. autolog() records every LLM call with its prompt, answer and token counts."""
    import mlflow

    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))
    mlflow.set_experiment(experiment)
    mlflow.openai.autolog()


if __name__ == "__main__":
    if os.getenv("MLFLOW_TRACKING_URI"):
        setup_tracing()
    result = answer(" ".join(sys.argv[1:]) or "How much does the Fiber 100 plan cost per month?")
    print(json.dumps(result, ensure_ascii=False, indent=2))
