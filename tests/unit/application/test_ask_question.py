from etics.application.chat import UNRELIABLE_ANSWER, ChatCitation
from etics.application.dto import VectorItem
from etics.application.read_models import (
    AssessmentView,
    ClauseView,
    ClauseWithAssessments,
    DocumentDetail,
)
from etics.application.use_cases.ask_question import AskQuestion
from etics.application.use_cases.query_documents import QueryDocuments
from etics.application.use_cases.search_legal_reference import SearchLegalReference
from etics.domain.services.document_verdict import MaxLevelPolicy
from tests.fakes.fakes import (
    FakeEmbedder,
    FakeLLMClient,
    FakePromptProvider,
    InMemoryApiQueries,
    InMemoryVectorStore,
)

DETAIL = DocumentDetail(
    1, "a.pdf", "CDI", "genere", "dev", "toxique", "pdf", 1, {"job_title": "Vendeur"}
)
ASSESSMENT = AssessmentView(
    "regles", "", "", "toxique_juridiquement", 80, "Durée excessive.", (), False, None
)
CLAUSES = [
    ClauseWithAssessments(
        ClauseView(7, 1, "Période d'essai de six mois.", "Essai", None), (ASSESSMENT,)
    )
]


def use_case(
    responses: list[dict[str, object]],
    *,
    documents: QueryDocuments | None = None,
    min_retrieval_score: float = 0.0,
) -> tuple[AskQuestion, FakeLLMClient]:
    queries = InMemoryApiQueries([], [DETAIL], {1: CLAUSES})
    store = InMemoryVectorStore()
    embedder = FakeEmbedder()
    store.upsert(
        "reference_juridique",
        [VectorItem("L1221-19", embedder.embed_query("période essai durée"), "Texte article.")],
    )
    llm = FakeLLMClient(responses)
    use = AskQuestion(
        llm=llm,
        embedder=embedder,
        legal_search=SearchLegalReference(embedder=embedder, store=store),
        documents=documents or QueryDocuments(queries=queries, policy=MaxLevelPolicy(threshold=50)),
        prompts=FakePromptProvider(),
        min_retrieval_score=min_retrieval_score,
    )
    return use, llm


def test_answer_citing_context_elements_is_accepted() -> None:
    use, _ = use_case(
        [{"answerable": True, "answer": "Six mois.", "citations": [{"kind": "clause", "id": "7"}]}]
    )

    answer = use.execute("Quelle est la durée ?", document_id=1)

    assert answer.answerable is True
    assert "Six mois." in answer.answer
    assert "Information, pas un avis juridique." in answer.answer
    assert answer.citations == (ChatCitation("clause", "7"),)


def test_citation_outside_context_is_rejected_then_repaired() -> None:
    use, _ = use_case(
        [
            {
                "answerable": True,
                "answer": "...",
                "citations": [{"kind": "article", "id": "L9999"}],
            },
            {
                "answerable": True,
                "answer": "Réparée.",
                "citations": [{"kind": "clause", "id": "7"}],
            },
        ]
    )

    answer = use.execute("Quelle est la durée ?", document_id=1)

    assert answer.answerable is True
    assert "Réparée." in answer.answer


def test_citation_outside_context_refused_if_repair_also_invalid() -> None:
    bad = {"answerable": True, "answer": "...", "citations": [{"kind": "article", "id": "L9999"}]}
    use, _ = use_case([bad, bad])

    answer = use.execute("Quelle est la durée ?", document_id=1)

    assert (answer.answerable, answer.answer) == (False, UNRELIABLE_ANSWER)


def test_off_topic_question_without_a_document_is_not_answerable() -> None:
    use, llm = use_case([], min_retrieval_score=999.0)

    answer = use.execute("Combien font deux et deux ?", document_id=None)

    assert (answer.answerable, answer.citations) == (False, ())
    assert llm.calls == []  # aucun appel : score sous le seuil


def test_document_with_no_usable_context_skips_the_llm_call() -> None:
    bare_detail = DocumentDetail(1, "a.pdf", "CDI", "genere", "dev", "toxique", "pdf", 1, None)
    queries = InMemoryApiQueries([], [bare_detail], {1: []})
    documents = QueryDocuments(queries=queries, policy=MaxLevelPolicy(threshold=50))
    use, llm = use_case([], documents=documents)

    answer = use.execute("Qui es-tu ?", document_id=1)

    assert (answer.answerable, answer.answer) == (False, UNRELIABLE_ANSWER)
    assert llm.calls == []


def test_no_leak_from_another_document() -> None:
    other_detail = DocumentDetail(2, "b.pdf", "CDD", "reel", "dev", "non_toxique", "pdf", 1, None)
    other_clause = ClauseWithAssessments(ClauseView(8, 1, "Texte du document b.", None, None), ())
    queries = InMemoryApiQueries([], [DETAIL, other_detail], {1: CLAUSES, 2: [other_clause]})
    documents = QueryDocuments(queries=queries, policy=MaxLevelPolicy(threshold=50))
    use, llm = use_case(
        [{"answerable": True, "answer": "Ok.", "citations": [{"kind": "clause", "id": "7"}]}],
        documents=documents,
    )

    use.execute("Quelle est la durée ?", document_id=1)

    sent = "\n".join(m.content for m in llm.calls[0])
    assert "Texte du document b." not in sent
    assert "b.pdf" not in sent


def test_label_dataset_never_appears_in_the_prompt() -> None:
    sentinel_detail = DocumentDetail(
        1,
        "a.pdf",
        "CDI",
        "genere",
        "dev",
        "ETIQUETTE_SENTINELLE",
        "pdf",
        1,
        {"job_title": "Vendeur"},
    )
    queries = InMemoryApiQueries([], [sentinel_detail], {1: CLAUSES})
    documents = QueryDocuments(queries=queries, policy=MaxLevelPolicy(threshold=50))
    use, llm = use_case(
        [{"answerable": True, "answer": "Ok.", "citations": [{"kind": "clause", "id": "7"}]}],
        documents=documents,
    )

    use.execute("Quelle est la durée ?", document_id=1)

    sent = "\n".join(m.content for m in llm.calls[0])
    assert "ETIQUETTE_SENTINELLE" not in sent
