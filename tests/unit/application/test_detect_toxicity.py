import pytest

from etics.application.document_detectors import (
    ClassifierDocumentDetector,
    PerClauseDocumentDetector,
)
from etics.application.dto import (
    ClauseDetection,
    ClauseOutcome,
    DetectionDocument,
    DetectionPlan,
    DocumentScore,
)
from etics.application.errors import DetectionRejectedError, LLMBudgetExceededError, NotFoundError
from etics.application.use_cases.detect_toxicity import DetectToxicity
from etics.domain.entities import Clause
from etics.domain.services.document_verdict import MaxLevelPolicy
from etics.domain.value_objects import (
    AssessmentSource,
    LabelDataset,
    Split,
    ToxicityLevel,
    ToxicityType,
)
from tests.fakes.fakes import (
    FakeDocumentDetector,
    InMemoryDetectionRepository,
    InMemoryToxicityRepository,
)


def document(document_id: int, nb_clauses: int = 2) -> DetectionDocument:
    clauses = tuple(
        Clause(position=i, text=f"clause {i}", clause_id=document_id * 10 + i)
        for i in range(1, nb_clauses + 1)
    )
    return DetectionDocument(document_id, f"c{document_id}.pdf", LabelDataset.TOXIC, clauses)


def hit(level: int) -> ClauseOutcome:
    kind = ToxicityType.LEGALLY_TOXIC if level >= 50 else ToxicityType.HEALTHY
    return ClauseOutcome(detection=ClauseDetection(kind, ToxicityLevel(level), "Raison."))


def build(
    detector: FakeDocumentDetector, docs: list[DetectionDocument]
) -> tuple[DetectToxicity, InMemoryToxicityRepository]:
    toxicity = InMemoryToxicityRepository()
    use_case = DetectToxicity(
        repository=InMemoryDetectionRepository({Split.DEV: docs}),
        toxicity=toxicity,
        detector=detector,
        policy=MaxLevelPolicy(threshold=50),
    )
    return use_case, toxicity


def test_results_are_saved_with_source_model_and_prompt_version() -> None:
    use_case, toxicity = build(FakeDocumentDetector([[hit(10), hit(70)]]), [document(1)])

    report = use_case.execute(Split.DEV)

    assert [a.clause_id for a in toxicity.saved] == [11, 12]
    assert {(a.source, a.model, a.prompt_version) for a in toxicity.saved} == {
        (AssessmentSource.RULES, "fake", "v0")
    }
    assert report.documents[0].nb_saved == 2


def test_findings_report_only_the_toxic_clauses_with_their_justification() -> None:
    use_case, _ = build(FakeDocumentDetector([[hit(10), hit(70)]]), [document(1)])

    item = use_case.execute(Split.DEV).documents[0]

    assert [(f.position, f.toxicity_type, f.level) for f in item.findings] == [
        (2, ToxicityType.LEGALLY_TOXIC, 70)
    ]
    assert item.findings[0].justification == "Raison."


def test_document_verdict_follows_the_policy() -> None:
    use_case, _ = build(FakeDocumentDetector([[hit(10), hit(70)]]), [document(1)])

    item = use_case.execute(Split.DEV).documents[0]

    assert (item.verdict_level, item.verdict_is_toxic) == (70, True)


def test_a_rejected_clause_is_reported_and_removes_the_verdict() -> None:
    failed = ClauseOutcome(failure="clause 2 : réponse invalide")
    use_case, toxicity = build(FakeDocumentDetector([[hit(70), failed]]), [document(1)])

    item = use_case.execute(Split.DEV).documents[0]

    assert item.failures == ("clause 2 : réponse invalide",)
    assert item.verdict_level is None
    assert len(toxicity.saved) == 1


def test_dry_run_writes_nothing_and_returns_the_plan() -> None:
    plan = DetectionPlan("fake", 4, 1, 900)
    detector = FakeDocumentDetector([], plan=plan)
    use_case, toxicity = build(detector, [document(1), document(2)])

    report = use_case.execute(Split.DEV, dry_run=True)

    assert report.plan == plan
    assert (toxicity.saved, detector.documents) == ([], [])


def test_max_clauses_truncates_and_gives_no_verdict_to_the_cut_document() -> None:
    detector = FakeDocumentDetector([[hit(70), hit(80)], [hit(5)]])
    use_case, toxicity = build(detector, [document(1), document(2, nb_clauses=3)])

    report = use_case.execute(Split.DEV, max_clauses=3)

    assert [len(d.clauses) for d in detector.documents] == [2, 1]
    assert len(toxicity.saved) == 3
    assert [d.verdict_level for d in report.documents] == [80, None]


def test_budget_exhaustion_stops_the_run_and_keeps_what_was_done() -> None:
    detector = FakeDocumentDetector(
        [[hit(70), hit(10)]], failure=LLMBudgetExceededError("plafond atteint"), fail_at=1
    )
    use_case, toxicity = build(detector, [document(1), document(2)])

    report = use_case.execute(Split.DEV)

    assert report.stopped_reason == "plafond atteint"
    assert len(report.documents) == 1
    assert len(toxicity.saved) == 2


def test_execute_document_detects_a_single_document_regardless_of_split() -> None:
    use_case, toxicity = build(FakeDocumentDetector([[hit(10), hit(70)]]), [document(1)])

    item = use_case.execute_document(1)

    assert (item.document_id, item.verdict_level, item.verdict_is_toxic) == (1, 70, True)
    assert len(toxicity.saved) == 2


def test_execute_document_on_an_unknown_id_is_an_error() -> None:
    use_case, _ = build(FakeDocumentDetector([]), [])

    with pytest.raises(NotFoundError, match="42"):
        use_case.execute_document(42)


def test_empty_split_is_an_error() -> None:
    use_case, _ = build(FakeDocumentDetector([]), [])

    with pytest.raises(NotFoundError, match="dev"):
        use_case.execute(Split.DEV)


def test_a_fully_scored_document_is_skipped_without_calling_the_detector() -> None:
    detector = FakeDocumentDetector([[hit(10), hit(70)]])
    toxicity = InMemoryToxicityRepository()
    use_case = DetectToxicity(
        repository=InMemoryDetectionRepository(
            {Split.DEV: [document(1), document(2)]}, already_scored={Split.DEV: {1}}
        ),
        toxicity=toxicity,
        detector=detector,
        policy=MaxLevelPolicy(threshold=50),
    )

    report = use_case.execute(Split.DEV)

    assert [d.document_id for d in detector.documents] == [2]
    assert report.nb_skipped == 1
    assert [item.document_id for item in report.documents] == [2]


def test_dry_run_also_skips_already_scored_documents_in_its_plan() -> None:
    plan = DetectionPlan("fake", 2, 0, 400)
    detector = FakeDocumentDetector([], plan=plan)
    use_case = DetectToxicity(
        repository=InMemoryDetectionRepository(
            {Split.DEV: [document(1), document(2)]}, already_scored={Split.DEV: {1}}
        ),
        toxicity=InMemoryToxicityRepository(),
        detector=detector,
        policy=MaxLevelPolicy(threshold=50),
    )

    report = use_case.execute(Split.DEV, dry_run=True)

    assert report.nb_skipped == 1
    assert [item.document_id for item in report.documents] == [2]


class RejectingDetector:
    source = AssessmentSource.LLM_ZERO
    model = "m"
    prompt_version = "p"

    def detect(self, clause: Clause, *, contract: object = None) -> ClauseDetection:
        if clause.position == 1:
            raise DetectionRejectedError("article inconnu")
        return ClauseDetection(ToxicityType.HEALTHY, ToxicityLevel(0), "ok")


def test_per_clause_adapter_turns_a_rejection_into_a_failure_and_goes_on() -> None:
    outcomes = PerClauseDocumentDetector(RejectingDetector()).detect_document(document(1))

    assert outcomes[0].failure == "clause 1 : article inconnu"
    assert outcomes[1].detection is not None


class FixedClassifier:
    model = "clf"

    def __init__(self, score: float, is_toxic: bool) -> None:
        self._result = DocumentScore(score, is_toxic)

    def classify(self, clauses: object) -> DocumentScore:
        return self._result


def test_classifier_adapter_writes_the_document_score_on_every_clause() -> None:
    detector = ClassifierDocumentDetector(FixedClassifier(0.83, True))

    outcomes = detector.detect_document(document(1, nb_clauses=3))

    assert len(outcomes) == 3
    for outcome in outcomes:
        assert outcome.detection is not None
        assert outcome.detection.level == ToxicityLevel(83)
        assert outcome.detection.toxicity_type is ToxicityType.MORALLY_TOXIC
    assert detector.source is AssessmentSource.EMBEDDINGS_ML
