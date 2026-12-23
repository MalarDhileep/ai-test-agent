"""RAG quality gate with DeepEval. Uses real LLM calls, so run it on demand:
    pytest evals -q            (all 30)
    $env:EVAL_LIMIT=5; pytest evals -q   (first 5, to save free quota)
"""
import json
import os

import pytest
from deepeval import assert_test
from deepeval.metrics import AnswerRelevancyMetric, ContextualRecallMetric, FaithfulnessMetric
from deepeval.test_case import LLMTestCase

from app.rag import ask
from evals.groq_judge import GroqJudge

GOLDEN = json.load(open("evals/golden.json", encoding="utf-8"))
GOLDEN = GOLDEN[: int(os.getenv("EVAL_LIMIT", len(GOLDEN)))]
judge = GroqJudge()


@pytest.mark.parametrize("item", GOLDEN, ids=[g["question"][:40] for g in GOLDEN])
def test_rag(item):
    out = ask(item["question"])
    case = LLMTestCase(input=item["question"], actual_output=out["answer"],
                       expected_output=item["expected_answer"], retrieval_context=out["contexts"])
    assert_test(case, [FaithfulnessMetric(threshold=0.8, model=judge, async_mode=False),
                       AnswerRelevancyMetric(threshold=0.7, model=judge, async_mode=False),
                       ContextualRecallMetric(threshold=0.7, model=judge, async_mode=False)])
