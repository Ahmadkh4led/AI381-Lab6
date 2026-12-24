from llm.eval.run_eval import exact


def test_exact_match_requires_every_key_fact():
    assert exact("The offer is a 20% discount for 3 months.", ["20% discount", "3 months"])
    assert not exact("The offer is a 20% discount.", ["20% discount", "3 months"])


def test_exact_match_normalises_arabic_indic_digits():
    assert exact("مدة الإشعار ٣٠ يوم", ["30 يوم"])


def test_exact_match_rejects_empty_expected_values():
    assert not exact("some answer", [])
