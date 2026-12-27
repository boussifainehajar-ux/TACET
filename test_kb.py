"""The knowledge base must be traceable: every rule quotes a real sentence of a real document."""
import json

import pytest

from tacet import symbolic
from tacet.rag import CORPUS

RULES = symbolic.knowledge_base()["rules"]


@pytest.mark.parametrize("rule", RULES, ids=lambda r: r["id"])
def test_quote_is_in_the_label(rule):
    doc = json.loads((CORPUS / f"{rule['doc']}.json").read_text(encoding="utf-8"))
    assert any(rule["quote"] in text for text in doc["sections"].values())


def test_rule_ids_are_unique():
    ids = [r["id"] for r in RULES]
    assert len(ids) == len(set(ids))
