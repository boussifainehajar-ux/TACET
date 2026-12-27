"""Retrieval and checking. These run without a language model."""
from tacet import rag

SOURCE = [("Metformin is contraindicated in patients with an eGFR below 30 mL/min.", {"id": "x"})]


def test_chunks_keep_every_sentence():
    text = "First point. Second point is longer. " * 60
    assert all(len(c) < 1300 for c in rag.chunk(text)) and set(rag.sentences(text)) <= set(rag.sentences(" ".join(rag.chunk(text))))


def test_checker_accepts_a_faithful_statement():
    ok, why = rag.verify({"sentence": 1, "text": "People with an eGFR below 30 must not take metformin."}, SOURCE)
    assert why is None and ok["quote"] == SOURCE[0][0]


def test_checker_rejects_new_numbers_wrong_topics_and_missing_sentences():
    assert rag.verify({"sentence": 1, "text": "Metformin is contraindicated below 45."}, SOURCE)[0] is None
    assert rag.verify({"sentence": 1, "text": "Bananas are a good source of energy for athletes."}, SOURCE)[0] is None
    assert rag.verify({"sentence": 7, "text": "Metformin is contraindicated."}, SOURCE)[0] is None


def test_search_limits_itself_to_the_drug_that_was_named():
    assert all(p["drug"] in ("tramadol", None) for p in rag.search("tramadol and weak kidneys"))


def test_far_away_question_is_met_with_silence(monkeypatch):
    monkeypatch.setattr(rag, "llm_status", lambda: None)
    assert rag.answer("Who won the football world cup in 1998?")["status"] == "silent"


def test_without_a_language_model_answers_are_verbatim(monkeypatch):
    monkeypatch.setattr(rag, "llm_status", lambda: None)
    a = rag.answer("Can someone with severe kidney disease take metformin?")
    assert a["status"] == "quotes"
    assert all(any(s["quote"] in p["text"] for p in a["passages"]) for s in a["statements"])


def test_model_answers_are_filtered(monkeypatch):
    monkeypatch.setattr(rag, "llm_status", lambda: "stub")
    monkeypatch.setattr(rag, "generate", lambda q, c: {"statements": [{"sentence": 1, "text": "Take 9999 mg.", "answers_question": "yes"}]})
    a = rag.answer("Can someone with severe kidney disease take metformin?")
    assert a["status"] == "silent" and a["rejected"]
