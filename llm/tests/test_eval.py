from llm.eval.run_eval import exact


def test_exact_match_requires_every_key_fact():
    assert exact("The offer is a 20% discount for 3 months.", ["20% discount", "3 months"])
    assert not exact("The offer is a 20% discount.", ["20% discount", "3 months"])


def test_exact_match_normalises_arabic_indic_digits():
    assert exact("مدة الإشعار ٣٠ يوم", ["30 يوم"])


def test_exact_match_rejects_empty_expected_values():
    assert not exact("some answer", [])


def test_golden_set_has_at_least_twenty_questions_and_five_arabic():
    import json
    from pathlib import Path

    golden = Path(__file__).parents[1] / "eval" / "golden.jsonl"
    rows = [json.loads(line) for line in golden.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) >= 20
    assert sum(row.get("lang") == "ar" for row in rows) >= 5
    assert len({row.get("id") for row in rows}) == len(rows)


def test_golden_set_contains_rag_and_prompt_injection_refusal_cases():
    import json
    from pathlib import Path

    golden = Path(__file__).parents[1] / "eval" / "golden.jsonl"
    rows = [json.loads(line) for line in golden.read_text(encoding="utf-8").splitlines() if line.strip()]
    kinds = {row.get("type") for row in rows}
    assert {"rag", "refusal"}.issubset(kinds)


def test_golden_set_rows_have_valid_schema_and_nonempty_expected_facts():
    import json
    from pathlib import Path

    golden = Path(__file__).parents[1] / "eval" / "golden.jsonl"
    rows = [json.loads(line) for line in golden.read_text(encoding="utf-8").splitlines() if line.strip()]
    for row in rows:
        assert row.get("id")
        assert row.get("lang") in {"ar", "en"}
        assert row.get("type") in {"rag", "tool", "refusal"}
        assert row.get("question", "").strip()
        assert isinstance(row.get("expected"), list) and row["expected"]
        assert all(isinstance(value, str) and value.strip() for value in row["expected"])
