"""Traduction entités anglaises ↔ colonnes SQL françaises (seul endroit où elle a lieu)."""

import json
from collections.abc import Mapping
from typing import Any

from etics.application.dto import IngestedDocument
from etics.domain.entities import (
    Clause,
    Contract,
    Document,
    LegalReference,
    QualityCheck,
    ToxicityAssessment,
)
from etics.domain.value_objects import (
    AssessmentSource,
    ChiffrageStatus,
    ClauseType,
    ToxicityLevel,
    ToxicityType,
)

LABEL_SOURCE_FOLDER = "dossier"


def to_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def document_params(document: Document) -> dict[str, Any]:
    return {
        "filename": document.filename,
        "source_url": document.source_url,
        "origine": document.origin.value if document.origin else None,
        "label_dataset": document.label_dataset.value if document.label_dataset else None,
        "label_source": LABEL_SOURCE_FOLDER if document.label_dataset else None,
        "group_id": document.group_id,
        "contract_type": document.contract_type.value if document.contract_type else None,
        "file_format": document.file_format,
        "sha256": document.sha256,
        "nb_pages": document.nb_pages,
        "ocr_used": document.ocr_used,
        "text_clean": document.text_clean,
        "split": document.split.value if document.split else None,
        "collected_at": document.collected_at,
    }


def clause_params(clause: Clause, document_id: int) -> dict[str, Any]:
    return {
        "document_id": document_id,
        "position": clause.position,
        "title": clause.title,
        "text": clause.text,
        "theme": clause.theme,
        "type_clause": clause.clause_type.value if clause.clause_type else None,
        "page": clause.page,
        "details": to_json(clause.details),
    }


def contract_params(contract: Contract, document_id: int) -> dict[str, Any]:
    return {
        "document_id": document_id,
        "employeur_nom": contract.employer_name,
        "intitule_poste": contract.job_title,
        "date_debut": contract.start_date,
        "date_fin": contract.end_date,
        "essai_duree_jours": contract.trial_period_days,
        "preavis_jours": contract.notice_days,
        "duree_hebdo_h": contract.weekly_hours,
        "forfait_jours": contract.day_package,
        "jours_conges": contract.paid_leave_days,
        "brut_ou_net": contract.gross_or_net,
        "salaire_base_brut_mensuel_tp": contract.monthly_gross_full_time,
        "taux_horaire_brut": contract.hourly_gross_rate,
        "part_variable_pct": contract.variable_pay_pct,
        "ratio_smic": contract.smic_ratio,
        "statut_chiffrage": contract.chiffrage_status.value if contract.chiffrage_status else None,
        "completude_pct": contract.completeness_pct,
        "details": to_json(contract.details),
    }


def assessment_params(assessment: ToxicityAssessment) -> dict[str, Any]:
    return {
        "clause_id": assessment.clause_id,
        "source": assessment.source.value,
        "modele": assessment.model,
        "prompt_version": assessment.prompt_version,
        "toxicity_type": assessment.toxicity_type.value,
        "level_pct": assessment.level.value,
        "justification": assessment.justification,
        "sources_citees": to_json(list(assessment.cited_sources)),
        "is_gold": assessment.is_gold,
        "annotateur": assessment.annotator,
        "date": assessment.created_at,
    }


def assessment_from_row(row: Mapping[str, Any]) -> ToxicityAssessment:
    return ToxicityAssessment(
        clause_id=row["clause_id"],
        source=AssessmentSource(row["source"]),
        toxicity_type=ToxicityType(row["toxicity_type"]),
        level=ToxicityLevel(row["level_pct"]),
        justification=row["justification"],
        model=row["modele"],
        prompt_version=row["prompt_version"],
        cited_sources=tuple(row["sources_citees"]),
        is_gold=row["is_gold"],
        annotator=row["annotateur"],
        created_at=row["date"],
    )


def finding_params(ingested: IngestedDocument, document_id: int) -> list[dict[str, Any]]:
    return [
        {
            "document_id": document_id,
            "dimension": finding.dimension,
            "regle": finding.rule,
            "severite": finding.severity,
            "message": finding.message,
        }
        for finding in ingested.findings
    ]


def ingested_clauses(ingested: IngestedDocument, document_id: int) -> list[dict[str, Any]]:
    return [clause_params(clause, document_id) for clause in ingested.clauses]


def reference_params(reference: LegalReference) -> dict[str, Any]:
    return {
        "type": reference.kind,
        "nom": reference.name,
        "texte": reference.text,
        "valeur": reference.value,
        "unite": reference.unit,
        "date_debut": reference.valid_from,
        "date_fin": reference.valid_to,
        "source_url": reference.source_url,
    }


def reference_from_row(row: Mapping[str, Any]) -> LegalReference:
    return LegalReference(
        kind=row["type"],
        name=row["nom"],
        source_url=row["source_url"],
        text=row["texte"],
        value=row["valeur"],
        unit=row["unite"],
        valid_from=row["date_debut"],
        valid_to=row["date_fin"],
        ref_id=row["ref_id"],
    )


def check_params(check: QualityCheck) -> dict[str, Any]:
    return {
        "entite": check.entity,
        "entite_id": check.entity_id,
        "dimension": check.dimension,
        "regle": check.rule,
        "severite": check.severity,
        "message": check.message,
        "date": check.created_at,
    }


def clause_from_row(row: Mapping[str, Any]) -> Clause:
    return Clause(
        position=row["position"],
        text=row["text"],
        clause_id=row["clause_id"],
        document_id=row["document_id"],
        title=row["title"],
        theme=row["theme"],
        clause_type=ClauseType(row["type_clause"]) if row["type_clause"] else None,
        page=row["page"],
        details=dict(row["details"] or {}),
    )


def contract_from_row(row: Mapping[str, Any]) -> Contract:
    status = row["statut_chiffrage"]
    return Contract(
        document_id=row["document_id"],
        employer_name=row["employeur_nom"],
        job_title=row["intitule_poste"],
        start_date=row["date_debut"],
        end_date=row["date_fin"],
        trial_period_days=row["essai_duree_jours"],
        notice_days=row["preavis_jours"],
        weekly_hours=row["duree_hebdo_h"],
        day_package=row["forfait_jours"],
        paid_leave_days=row["jours_conges"],
        gross_or_net=row["brut_ou_net"],
        monthly_gross_full_time=row["salaire_base_brut_mensuel_tp"],
        hourly_gross_rate=row["taux_horaire_brut"],
        variable_pay_pct=row["part_variable_pct"],
        smic_ratio=row["ratio_smic"],
        chiffrage_status=ChiffrageStatus(status) if status else None,
        completeness_pct=row["completude_pct"],
        details=dict(row["details"] or {}),
    )
