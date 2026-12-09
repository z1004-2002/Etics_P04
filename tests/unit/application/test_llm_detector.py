from typing import Any

import pytest

from etics.application.dto import FewshotExample, VectorItem
from etics.application.errors import ConfigurationError, DetectionRejectedError
from etics.application.fewshot import FewshotLibrary
from etics.application.llm_detector import LlmRagFewshotDetector
from etics.application.use_cases.load_legal_reference import LEGAL_COLLECTION
from etics.application.use_cases.search_legal_reference import SearchLegalReference
from etics.domain.entities import Clause
from etics.domain.value_objects import AssessmentSource, ToxicityLevel, ToxicityType
from tests.fakes.fakes import FakeEmbedder, FakeLLMClient, FakePromptProvider, InMemoryVectorStore

LIBRARY = FewshotLibrary(
    (
        FewshotExample("astreinte permanente nuit week-end", ToxicityType.LEGALLY_TOXIC, 85, "A."),
        FewshotExample("horaires hebdomadaires réguliers", ToxicityType.HEALTHY, 5, "B."),
    )
)
CLAUSE = Clause(1, "Le salarié reste disponible nuit et week-end sans compensation.")


def answer(**changes: Any) -> dict[str, Any]:
    base = {
        "toxicity_type": "toxique_juridiquement",
        "level": 80,
        "justification": "Disponibilité permanente sans contrepartie.",
        "cited_articles": [],
    }
    return {**base, **changes}


def retriever() -> SearchLegalReference:
    embedder, store = FakeEmbedder(), InMemoryVectorStore()
    text = "Article L3121-1 durée du travail effectif disponibilité"
    store.upsert(
        LEGAL_COLLECTION,
        [VectorItem("a", embedder.embed_passages([text])[0], text, {"number": "L3121-1"})],
    )
    return SearchLegalReference(embedder=embedder, store=store)


def build(
    llm: FakeLLMClient, *, rag: bool = False, fewshot: bool = False, **extra: Any
) -> LlmRagFewshotDetector:
    return LlmRagFewshotDetector(
        llm=llm,
        prompts=FakePromptProvider(),
        embedder=FakeEmbedder(),
        library=LIBRARY,
        retriever=retriever() if rag else None,
        use_rag=rag,
        use_fewshot=fewshot,
        fewshot_k=1,
        **extra,
    )


@pytest.mark.parametrize(
    ("rag", "fewshot", "source"),
    [
        (False, False, AssessmentSource.LLM_ZERO),
        (False, True, AssessmentSource.LLM_FEWSHOT),
        (True, False, AssessmentSource.LLM_RAG),
        (True, True, AssessmentSource.LLM_RAG_FEWSHOT),
    ],
)
def test_the_four_variants_have_their_own_source(
    rag: bool, fewshot: bool, source: AssessmentSource
) -> None:
    assert build(FakeLLMClient(), rag=rag, fewshot=fewshot).source is source


def test_valid_answer_becomes_a_detection_with_model_and_prompt_version() -> None:
    detector = build(FakeLLMClient([answer()]))

    result = detector.detect(CLAUSE)

    assert result.toxicity_type is ToxicityType.LEGALLY_TOXIC
    assert result.level == ToxicityLevel(80)
    assert detector.model == "fake-model"
    assert detector.prompt_version == "detection_v1"


def test_cited_article_present_in_the_provided_articles_is_kept() -> None:
    detector = build(FakeLLMClient([answer(cited_articles=["l3121-1"])]), rag=True)

    result = detector.detect(CLAUSE)

    assert result.cited_sources == ("L3121-1",)


def test_cited_article_absent_from_the_provided_articles_is_rejected() -> None:
    detector = build(FakeLLMClient([answer(cited_articles=["L9999-9"])]), rag=True)

    with pytest.raises(DetectionRejectedError, match="L9999-9"):
        detector.detect(CLAUSE)


def test_any_citation_falls_back_to_healthy_when_no_article_is_provided() -> None:
    detector = build(FakeLLMClient([answer(cited_articles=["L3121-1"])]), rag=False)

    result = detector.detect(CLAUSE)

    assert result.toxicity_type is ToxicityType.HEALTHY
    assert result.level == ToxicityLevel(0)
    assert result.cited_sources == ()


@pytest.mark.parametrize(
    "bad",
    [{"level": 120}, {"level": "haut"}, {"toxicity_type": "inconnue"}, {"justification": " "}],
)
def test_malformed_answers_are_rejected(bad: dict[str, Any]) -> None:
    detector = build(FakeLLMClient([answer(**bad)]))

    with pytest.raises(DetectionRejectedError):
        detector.detect(CLAUSE)


def test_prompt_contains_the_closest_example_and_the_retrieved_article() -> None:
    llm = FakeLLMClient([answer()])

    build(llm, rag=True, fewshot=True).detect(CLAUSE)

    user_message = llm.calls[0][1].content
    assert "astreinte permanente nuit week-end" in user_message
    assert "horaires hebdomadaires réguliers" not in user_message  # k=1 : le plus proche seul
    assert "[L3121-1]" in user_message
    assert CLAUSE.text in user_message


def test_zero_shot_prompt_has_neither_examples_nor_articles() -> None:
    llm = FakeLLMClient([answer()])

    build(llm).detect(CLAUSE)

    user_message = llm.calls[0][1].content
    assert "Exemples" not in user_message
    assert "Articles" not in user_message


def test_fewshot_example_close_to_a_held_out_clause_is_refused_at_construction() -> None:
    with pytest.raises(ConfigurationError, match="Fuite few-shot"):
        build(
            FakeLLMClient(),
            fewshot=True,
            protected_texts=["astreinte permanente nuit week-end"],
            leak_similarity=0.8,
        )


def test_plan_counts_calls_without_calling_the_llm() -> None:
    llm = FakeLLMClient()

    plan = build(llm).plan([CLAUSE, Clause(2, "Autre clause")])

    assert (plan.nb_calls, plan.nb_cached, llm.calls) == (2, 0, [])
    assert plan.estimated_prompt_tokens > 0
