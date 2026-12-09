"""Interface en ligne de commande (Typer) : appelle les cas d'usage, sans logique métier."""

import dataclasses
import json
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any

import typer

from etics.application.chat import ChatAnswer, ChatPlan
from etics.application.dataset import DatasetReport, DedupeReport, ShortcutReport, ShortcutScore
from etics.application.dto import (
    ContractExtraction,
    DetectionReport,
    DocumentDetection,
    ExtractionPlan,
    IngestReport,
    IngestStatus,
    SplitReport,
    TrainingReport,
)
from etics.application.evaluation import (
    EvaluationReport,
    GroupMetrics,
    MethodEvaluation,
    WarehouseReport,
)
from etics.application.evaluation_export import (
    baseline_row,
    false_negative_rows,
    flagged_in_non_toxic_rows,
    method_rows,
)
from etics.application.extraction_verification import FieldAccuracy
from etics.application.legal import LegalLoadReport
from etics.application.quality_summary import QualitySummary, summarize_quality
from etics.application.token_usage import TokenTotals
from etics.container import (
    DetectionMethod,
    build_analyze_dataset,
    build_ask_question,
    build_assign_splits,
    build_check_shortcuts,
    build_detect_toxicity,
    build_evaluate_methods,
    build_evaluation_export,
    build_export_review,
    build_group_near_duplicates,
    build_import_review,
    build_ingest_folder,
    build_inspect_document,
    build_load_legal_reference,
    build_load_warehouse,
    build_measure_extraction_accuracy,
    build_preview_extraction,
    build_recompute_smic_ratios,
    build_sample_for_verification,
    build_sample_legal_articles,
    build_search_legal_reference,
    build_token_usage_summary,
    build_train_classifier,
    load_settings,
)
from etics.domain.errors import EticsError
from etics.domain.services.metrics import ConfidenceInterval
from etics.domain.value_objects import LabelDataset, Split
from etics.logging_config import configure_logging

app = typer.Typer(help="ETICS : contrats de travail → données structurées → clauses toxiques.")

reference_app = typer.Typer(help="Référentiel juridique (Code du travail) et recherche.")
app.add_typer(reference_app, name="reference")

dataset_app = typer.Typer(help="Jeu de données : contrôle des étiquettes, doublons, découpage.")
app.add_typer(dataset_app, name="dataset")

review_app = typer.Typer(help="Relecture manuelle facultative de clauses signalées.")
app.add_typer(review_app, name="review")

extraction_app = typer.Typer(help="Vérification manuelle de l'extraction (calibrage M12).")
app.add_typer(extraction_app, name="extraction")

chat_app = typer.Typer(help="Chatbot ancré : un document, ou le droit du travail.")
app.add_typer(chat_app, name="chat")

FileArgument = Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="PDF, DOCX ou TXT")]
SheetOption = Annotated[
    Path | None, typer.Option(help="Fichier CSV (défaut : DATA_DIR/verification)")
]


@app.callback()
def main() -> None:
    """Point d'entrée commun : configure le logging."""
    configure_logging(load_settings().log_level)


def _fail(error: EticsError) -> typer.Exit:
    typer.echo(f"Erreur : {error}", err=True)
    return typer.Exit(code=1)


@app.command()
def inspect(file: FileArgument) -> None:
    """Affiche les paragraphes numérotés (texte anonymisé) tels que le LLM les recevrait."""
    try:
        report = build_inspect_document(load_settings()).execute(file)
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(
        f"sha256={report.sha256} format={report.file_format} pages={report.nb_pages} "
        f"ocr={report.ocr_used} paragraphes={len(report.paragraphs)}"
    )
    for paragraph in report.paragraphs:
        typer.echo(f"[{paragraph.paragraph_id}] {paragraph.text}")


@app.command()
def extract(
    file: FileArgument,
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Estime sans appeler le LLM")] = False,
) -> None:
    """Extrait clauses et champs du contrat avec le LLM (texte anonymisé uniquement)."""
    use_case = build_preview_extraction(load_settings())
    try:
        if dry_run:
            typer.echo(_format_plan(use_case.plan(file)))
        else:
            typer.echo(_format_extraction(use_case.execute(file)))
    except EticsError as error:
        raise _fail(error) from error


@app.command()
def ingest(
    folder: Annotated[Path, typer.Argument(exists=True, file_okay=False, help="Dossier")],
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Estime sans appeler le LLM")] = False,
) -> None:
    """Ingère un dossier ; l'étiquette est le nom du dossier parent (LABEL_FOLDERS)."""
    try:
        report = build_ingest_folder(load_settings()).execute(folder, dry_run=dry_run)
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(_format_ingest_report(report))


def _format_ingest_report(report: IngestReport) -> str:
    lines = [f"{item.status.value:<10} {item.path}" for item in report.items]
    lines += [f"  ! {item.path.name} : {item.warning}" for item in report.items if item.warning]
    lines += [
        f"  ✗ {item.path.name} : {item.reason}"
        for item in report.items
        if item.status in (IngestStatus.REJECTED, IngestStatus.NOT_PROCESSED)
    ]
    counts = ", ".join(f"{s.value}={report.count(s)}" for s in IngestStatus if report.count(s))
    lines.append(f"Total : {len(report.items)} fichier(s) — {counts or 'aucun'}")
    if not report.dry_run:
        lines.append(_format_quality_summary(summarize_quality(report)))
    if report.dry_run:
        lines.append(
            f"[dry-run] modèle={report.model_id} appels≤{report.nb_calls} "
            f"(déjà en cache : {report.nb_cached}) jetons d'entrée estimés≈"
            f"{report.estimated_prompt_tokens} — aucun appel effectué, base non consultée"
        )
    return "\n".join(lines)


def _format_quality_summary(summary: QualitySummary) -> str:
    mean = f"{summary.mean_completeness_pct} %" if summary.mean_completeness_pct else "n/a"
    lines = [f"Qualité : {summary.nb_documents} document(s) extrait(s), complétude moyenne {mean}"]
    lines += [f"  {fill.field:<26} {fill.filled}/{fill.total}" for fill in summary.field_fills]
    lines += [f"  rejet x{count} : {reason}" for reason, count in summary.rejection_reasons]
    lines += [f"  ✗ rejet SANS motif : {path}" for path in summary.unexplained]
    return "\n".join(lines)


def _format_plan(plan: ExtractionPlan) -> str:
    return (
        f"[dry-run] modèle={plan.model_id} appels={plan.nb_calls} "
        f"(déjà en cache : {plan.nb_cached}) "
        f"jetons d'entrée estimés≈{plan.estimated_prompt_tokens} — aucun appel effectué"
    )


def _format_extraction(extraction: ContractExtraction) -> str:
    payload: dict[str, Any] = {
        "contract_type": extraction.contract_type,
        "contract": dataclasses.asdict(extraction.contract),
        "clauses": [dataclasses.asdict(clause) for clause in extraction.clauses],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2, default=str)


@reference_app.command("load")
def reference_load(
    folder: Annotated[
        Path | None, typer.Option(help="Dossier de PDF (défaut : LEGAL_PDF_DIR)")
    ] = None,
    version_date: Annotated[
        datetime | None,
        typer.Option(formats=["%Y-%m-%d"], help="Date de version si le PDF n'en indique pas"),
    ] = None,
) -> None:
    """Analyse les PDF du Code du travail, les enregistre et les indexe (sans LLM)."""
    settings = load_settings()
    source = folder or settings.legal_pdf_dir
    if not source.is_dir():
        raise _fail(EticsError(f"Dossier introuvable : {source}"))
    try:
        report = build_load_legal_reference(settings).execute(
            source, default_version=version_date.date() if version_date else None
        )
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(_format_legal_report(report))


@reference_app.command("search")
def reference_search(
    query: Annotated[str, typer.Argument(help="Texte de la recherche")],
    limit: Annotated[int, typer.Option(min=1, max=20, help="Nombre de résultats")] = 5,
) -> None:
    """Recherche sémantique dans les articles indexés."""
    try:
        hits = build_search_legal_reference(load_settings()).execute(query, limit=limit)
    except EticsError as error:
        raise _fail(error) from error
    if not hits:
        typer.echo("Aucun article indexé : lancer d'abord `etics reference load`.")
    for hit in hits:
        number = hit.metadata.get("number", hit.item_id)
        extract = " ".join(hit.text.split())[:200]
        typer.echo(f"{hit.score:.3f}  {number}  {extract}")


@reference_app.command("sample")
def reference_sample(
    n: Annotated[int, typer.Option(help="Articles à vérifier à la main")] = 20,
    seed: Annotated[int | None, typer.Option(help="Graine (défaut : SPLIT_SEED)")] = None,
    output: SheetOption = None,
    force: Annotated[bool, typer.Option("--force", help="Écrase une feuille existante")] = False,
) -> None:
    """Écrit la feuille de vérification manuelle d'un échantillon d'articles chargés."""
    settings = load_settings()
    path = output or settings.data_dir / "verification" / "echantillon_articles.csv"
    try:
        count = build_sample_legal_articles(settings).execute(
            path, n=n, seed=settings.split_seed if seed is None else seed, overwrite=force
        )
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(f"{count} article(s) tiré(s) → {path}")
    typer.echo("Compléter `true_value` avec le texte tel qu'il figure dans le PDF source.")


@reference_app.command("accuracy")
def reference_accuracy(
    sheet: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="CSV complété")],
) -> None:
    """Conformité du texte extrait sur les lignes vérifiées (même mesure que M12)."""
    try:
        lines = build_measure_extraction_accuracy().execute(sheet)
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(_format_accuracy(lines))


def _format_legal_report(report: LegalLoadReport) -> str:
    lines = []
    for item in report.files:
        if item.parse is None:
            lines.append(f"✗ {item.path.name} : {item.error}")
            continue
        parse = item.parse
        lines.append(f"{item.path.name} : {len(parse.articles)} article(s)")
        if parse.pages_without_article:
            lines.append(f"  ! pages sans article : {list(parse.pages_without_article)}")
        if parse.empty_articles:
            lines.append(f"  ! articles au texte vide (non chargés) : {list(parse.empty_articles)}")
        if parse.duplicate_articles:
            lines.append(f"  ! articles en doublon (ignorés) : {list(parse.duplicate_articles)}")
    lines.append(f"Total : {report.inserted} nouveau(x) en base, {report.indexed} indexé(s).")
    return "\n".join(lines)


@dataset_app.command("report")
def dataset_report() -> None:
    """Équilibre des classes (par origine, type de contrat) ; alerte si un groupe fuit."""
    try:
        report = build_analyze_dataset(load_settings()).execute()
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(_format_dataset_report(report))
    if report.mixed_groups:
        raise typer.Exit(code=1)


def _format_crosstab(title: str, table: Mapping[str, Mapping[str, int]]) -> list[str]:
    lines = [f"{title} :"]
    for key, counts in table.items():
        lines.append(f"  {key:<16} " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    return lines


def _format_mixed_groups(groups: Mapping[str, tuple[int, ...]]) -> list[str]:
    return [
        f"✗ BLOQUANT : groupe {key} présent dans les deux dossiers (documents {ids})"
        for key, ids in groups.items()
    ]


def _format_dataset_report(report: DatasetReport) -> str:
    labels = ", ".join(f"{k}={v}" for k, v in sorted(report.by_label.items()))
    lines = [f"{report.total} document(s) : {labels}"]
    lines += _format_crosstab("Origine", report.by_origin)
    lines += _format_crosstab("Type de contrat", report.by_contract_type)
    lines.append(f"{report.grouped_documents} document(s) dans un groupe de quasi-doublons")
    lines += _format_mixed_groups(report.mixed_groups)
    if "inconnu" in report.by_origin:
        lines.append(
            "! origine inconnue pour certains documents : ventilation par origine partielle"
        )
    return "\n".join(lines)


@dataset_app.command("dedupe")
def dataset_dedupe() -> None:
    """Détecte les quasi-doublons (NEAR_DUPLICATE_*) et écrit `group_id`."""
    try:
        report = build_group_near_duplicates(load_settings()).execute()
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(_format_dedupe_report(report))
    if report.mixed_groups:
        raise typer.Exit(code=1)


def _format_dedupe_report(report: DedupeReport) -> str:
    lines = [
        f"{report.nb_documents} document(s), seuil {report.threshold} "
        f"({report.ngram}-grammes de mots) : {len(report.groups)} groupe(s) de quasi-doublons"
    ]
    lines += [f"  g{group[0]} : documents {group}" for group in report.groups]
    lines += _format_mixed_groups(report.mixed_groups)
    return "\n".join(lines)


@dataset_app.command("shortcuts")
def dataset_shortcuts() -> None:
    """Classifieur de référence (longueur, origine, type) : détecte une fuite de style."""
    try:
        report = build_check_shortcuts(load_settings()).execute()
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(_format_shortcuts(report))


def _format_shortcuts(report: ShortcutReport) -> str:
    score = report.score
    features = ", ".join(score.features)
    if score.accuracy is None:
        return f"{report.nb_documents} document(s) : trop peu par classe pour mesurer."
    lines = [
        f"Exactitude du classifieur de référence : {score.accuracy:.0%} "
        f"(validation croisée groupée, {score.folds} plis ; variables : {features})",
        f"Référence (classe majoritaire) : {report.majority_accuracy:.0%} ; "
        f"alerte au-delà de {report.max_accuracy:.0%}",
    ]
    if report.suspicious:
        lines.append(
            "✗ ALERTE : le dossier se devine sans lire le contrat (fuite de style possible)"
        )
    return "\n".join(lines)


@dataset_app.command("split")
def dataset_split(
    seed: Annotated[int | None, typer.Option(help="Graine (défaut : SPLIT_SEED)")] = None,
) -> None:
    """Découpage par document, stratifié par étiquette et groupé par quasi-doublons."""
    settings = load_settings()
    try:
        report = build_assign_splits(settings).execute(
            seed=settings.split_seed if seed is None else seed
        )
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(_format_split_report(report))


def _format_split_report(report: SplitReport) -> str:
    lines = []
    for split in Split:
        counts = report.counts[split]
        total = sum(counts.values())
        detail = ", ".join(f"{label.value}={counts[label]}" for label in LabelDataset)
        lines.append(f"{split.value:<6} {total:>4} document(s) ({detail})")
    if report.unlabeled:
        lines.append(f"! {report.unlabeled} document(s) sans étiquette de dossier : hors split")
    return "\n".join(lines)


@app.command("train-classifier")
def train_classifier() -> None:
    """Entraîne le classifieur de niveau 2 sur le split `train` uniquement (sans LLM)."""
    try:
        report = build_train_classifier(load_settings()).execute()
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(_format_training(report))


def _format_training(report: TrainingReport) -> str:
    lines = [
        f"Entraîné sur {report.nb_documents} document(s) de `train` "
        f"({report.nb_toxic} toxique(s)) ; modèle : {report.model_path}"
    ]
    if report.cv_accuracy is None or report.cv_f1_toxic is None:
        lines.append("Validation croisée non réalisée (corpus trop petit).")
    else:
        lines.append(
            f"Validation croisée ({report.cv_folds} plis, par document) : "
            f"exactitude={report.cv_accuracy:.2f} F1(toxique)={report.cv_f1_toxic:.2f}"
        )
    return "\n".join(lines)


@app.command()
def detect(
    method: Annotated[DetectionMethod, typer.Option(help="Méthode de détection")],
    split: Annotated[Split, typer.Option(help="Jeu à traiter (jamais tout le corpus)")],
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Estime sans appeler le LLM")] = False,
    max_clauses: Annotated[
        int | None, typer.Option(min=1, help="Plafond de clauses traitées")
    ] = None,
) -> None:
    """Détecte les clauses toxiques d'un split et écrit les résultats dans `toxicite`."""
    try:
        report = build_detect_toxicity(load_settings(), method).execute(
            split, dry_run=dry_run, max_clauses=max_clauses
        )
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(_format_detection(report))


def _format_detection(report: DetectionReport) -> str:
    lines = []
    for item in report.documents:
        folder = item.label_dataset.value if item.label_dataset else "sans étiquette"
        lines.append(
            f"{item.filename} [{folder}] clauses={item.nb_clauses} "
            f"écrites={item.nb_saved} {_format_verdict(item)}"
        )
        lines += [f"  ✗ {failure}" for failure in item.failures]
        lines += [
            f"  · clause {finding.position} [{finding.toxicity_type.value}, "
            f"niveau {finding.level}] : {finding.justification}"
            for finding in item.findings
        ]
    total = sum(item.nb_clauses for item in report.documents)
    lines.append(
        f"Méthode {report.method}, split {report.split.value} : "
        f"{len(report.documents)} document(s), {total} clause(s)."
        + (f" {report.nb_skipped} déjà traité(s), ignoré(s)." if report.nb_skipped else "")
    )
    if report.plan is not None:
        plan = report.plan
        lines.append(
            f"[dry-run] modèle={plan.model_id} appels={plan.nb_calls} "
            f"(déjà en cache : {plan.nb_cached}) jetons d'entrée estimés≈"
            f"{plan.estimated_prompt_tokens} — aucun appel effectué, rien écrit"
        )
    elif report.dry_run:
        lines.append("[dry-run] aucun appel LLM pour cette méthode ; rien n'a été écrit.")
    if report.stopped_reason:
        lines.append(f"! Arrêt anticipé : {report.stopped_reason}")
    return "\n".join(lines)


def _format_verdict(item: DocumentDetection) -> str:
    if item.verdict_level is None:
        return "verdict -"
    return f"niveau {item.verdict_level} {'toxique' if item.verdict_is_toxic else 'sain'}"


@app.command("load-warehouse")
def load_warehouse() -> None:
    """Recharge l'entrepôt (schéma en étoile `dwh`) depuis la base opérationnelle."""
    try:
        report = build_load_warehouse(load_settings()).execute()
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(_format_warehouse(report))


def _format_warehouse(report: WarehouseReport) -> str:
    lines = [f"{table:<24} {count:>7} ligne(s)" for table, count in report.counts.items()]
    return "\n".join(["Entrepôt rechargé :", *lines])


@app.command("recompute-ratios")
def recompute_ratios() -> None:
    """Recalcule `ratio_smic` pour chaque contrat selon la valeur SMIC en vigueur à sa date."""
    settings = load_settings()
    try:
        report = build_recompute_smic_ratios(settings).execute()
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(
        f"{report.updated} ratio(s) calculé(s), {report.skipped} contrat(s) sans valeur "
        "sourcée pour leur date (ratio_smic laissé vide)."
    )


@app.command()
def evaluate(
    split: Annotated[Split, typer.Option(help="Jeu à mesurer (le seuil vient de `dev`)")],
    confirm_test: Annotated[
        bool, typer.Option("--confirm-test", help="Autorise la mesure unique sur `test`")
    ] = False,
    export: Annotated[
        bool, typer.Option(help="Écrit les CSV et la figure de comparaison (DATA_DIR/evaluation)")
    ] = True,
) -> None:
    """Évalue chaque méthode au niveau document (seuil choisi sur `dev`, jamais sur `test`)."""
    settings = load_settings()
    try:
        report = build_evaluate_methods(settings).execute(split, confirm_test=confirm_test)
        baseline = build_check_shortcuts(settings).execute().score
    except EticsError as error:
        raise _fail(error) from error
    tokens = build_token_usage_summary(settings)
    typer.echo(_format_evaluation(report, baseline, tokens))
    if export:
        paths = build_evaluation_export().write(
            split,
            [*method_rows(report), *filter(None, [baseline_row(baseline)])],
            false_negative_rows(report),
            flagged_in_non_toxic_rows(report),
            settings.data_dir / "evaluation",
        )
        typer.echo("\nExporté : " + ", ".join(str(p) for p in paths))


def _fmt(value: float | None) -> str:
    return "n/d" if value is None else f"{value:.2f}"


def _format_evaluation(
    report: EvaluationReport, baseline: ShortcutScore, tokens: Mapping[str, TokenTotals]
) -> str:
    lines = [f"Split {report.split.value} — niveau document (étiquette = dossier)"]
    if not report.methods:
        lines.append("Aucune méthode évaluée : lancer `etics detect` sur ce split.")
    for item in report.methods:
        lines += _format_method(item, report.min_precision)
    lines.append(f"\nTémoin trivial (M13) : exactitude={_fmt(baseline.accuracy)}")
    if report.clause_stats:
        lines.append("\nStatistiques descriptives (taux de clauses signalées, pas une justesse) :")
        lines += _format_clause_stats(report)
    if tokens:
        lines.append("\nJetons consommés depuis le dernier vidage du journal, par modèle :")
        lines += [
            f"  {model} : {t.calls} appel(s), {t.prompt_tokens + t.completion_tokens} jeton(s)"
            for model, t in sorted(tokens.items())
        ]
    return "\n".join(lines)


def _format_ci(ci: ConfidenceInterval | None) -> str:
    return "" if ci is None else f" IC95=[{ci.lower:.2f}; {ci.upper:.2f}]"


def _format_method(item: MethodEvaluation, min_precision: float) -> list[str]:
    lines = [
        f"\n{item.method} — documents évalués {item.nb_scored}/{item.nb_in_split}"
        f" — appels LLM={item.nb_calls}"
    ]
    if item.confusion is None:
        lines.append(f"  aucun seuil sur dev avec précision ≥ {min_precision:.2f} : pas de verdict")
    else:
        matrix = item.confusion
        lines.append(
            f"  seuil={item.threshold} (choisi sur dev, précision min {min_precision:.2f})  "
            f"TP={matrix.tp} FP={matrix.fp} FN={matrix.fn} TN={matrix.tn}"
        )
        lines.append(
            f"  précision={_fmt(matrix.precision)}{_format_ci(item.precision_ci)} "
            f"rappel={_fmt(matrix.recall)}{_format_ci(item.recall_ci)} "
            f"F1={_fmt(matrix.f1)}{_format_ci(item.f1_ci)} exactitude={_fmt(matrix.accuracy)}"
        )
    lines.append(
        f"  ROC-AUC={_fmt(item.roc_auc)}{_format_ci(item.roc_auc_ci)} "
        f"PR-AUC={_fmt(item.pr_auc)}{_format_ci(item.pr_auc_ci)}"
    )
    for title, groups in (("origine", item.by_origin), ("type de contrat", item.by_contract_type)):
        if groups:
            lines.append(f"  par {title} : " + "; ".join(_format_group(g) for g in groups))
    if item.false_negatives:
        lines.append(f"  faux négatifs (toxique, rien signalé) : {list(item.false_negatives)}")
    if item.flagged_in_non_toxic:
        lines.append(f"  signalé dans non_toxique (à relire) : {list(item.flagged_in_non_toxic)}")
    return lines


def _format_group(group: GroupMetrics) -> str:
    matrix = group.confusion
    return f"{group.name} (rappel {_fmt(matrix.recall)}, précision {_fmt(matrix.precision)})"


def _format_clause_stats(report: EvaluationReport) -> list[str]:
    totals: dict[tuple[str, str, str], list[int]] = {}
    for stat in report.clause_stats:
        key = (str(stat.method), stat.label_dataset.value, stat.clause_type or "sans type")
        counts = totals.setdefault(key, [0, 0])
        counts[0] += stat.nb_clauses
        counts[1] += stat.nb_flagged
    return [
        f"  {method} | dossier {label} | {kind} : {flagged}/{total} signalée(s)"
        for (method, label, kind), (total, flagged) in sorted(totals.items())
    ]


@extraction_app.command("sample")
def extraction_sample(
    n: Annotated[int, typer.Option(help="Documents à vérifier, répartis entre les dossiers")] = 20,
    seed: Annotated[int | None, typer.Option(help="Graine (défaut : SPLIT_SEED)")] = None,
    output: SheetOption = None,
    force: Annotated[bool, typer.Option("--force", help="Écrase une feuille existante")] = False,
) -> None:
    """Écrit la feuille de vérification : valeurs extraites à comparer au contrat d'origine."""
    settings = load_settings()
    path = output or settings.data_dir / "verification" / "echantillon.csv"
    try:
        count = build_sample_for_verification(settings).execute(
            path,
            nb_documents=n,
            seed=settings.split_seed if seed is None else seed,
            overwrite=force,
        )
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(f"{count} document(s) tiré(s) → {path}")
    typer.echo("Compléter `true_value` (ABSENT si l'information n'est pas dans le contrat).")


@extraction_app.command("accuracy")
def extraction_accuracy(
    sheet: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="CSV complété")],
) -> None:
    """Exactitude par champ sur les lignes vérifiées (valeur vraie renseignée)."""
    try:
        lines = build_measure_extraction_accuracy().execute(sheet)
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(_format_accuracy(lines))


def _format_accuracy(lines: tuple[FieldAccuracy, ...]) -> str:
    rows = [
        f"{line.field:<26} {line.correct}/{line.verified} "
        f"({'n/a' if line.accuracy is None else f'{line.accuracy:.0%}'})"
        f"  non vérifiés : {line.unverified}"
        for line in lines
    ]
    return "\n".join(rows) or "Feuille vide."


@review_app.command("export")
def review_export(
    n: Annotated[int, typer.Option(help="Nombre de clauses signalées à relire")] = 50,
    seed: Annotated[int | None, typer.Option(help="Graine (défaut : SPLIT_SEED)")] = None,
    output: Annotated[Path | None, typer.Option(help="CSV (défaut : DATA_DIR/review)")] = None,
    force: Annotated[bool, typer.Option("--force", help="Écrase une feuille existante")] = False,
) -> None:
    """Exporte un échantillon de clauses signalées (texte anonymisé, sans étiquette de dossier)."""
    settings = load_settings()
    path = output or settings.data_dir / "review" / "relecture.csv"
    try:
        count = build_export_review(settings).execute(
            path, n=n, seed=settings.split_seed if seed is None else seed, overwrite=force
        )
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(f"{count} clause(s) exportée(s) → {path}")
    typer.echo(
        "Renseigner review_type (saine|toxique_moralement|toxique_juridiquement) et review_level."
    )


@review_app.command("import")
def review_import(
    sheet: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="CSV relu")],
    annotator: Annotated[str | None, typer.Option(help="Nom du relecteur par défaut")] = None,
) -> None:
    """Réimporte les corrections (`annotation`, `is_gold`) ; jamais d'écrasement."""
    try:
        report = build_import_review(load_settings()).execute(sheet, annotator=annotator)
    except EticsError as error:
        raise _fail(error) from error
    typer.echo(
        f"{report.imported} correction(s) importée(s), {report.skipped} ligne(s) non relue(s)"
    )
    for message in report.errors:
        typer.echo(f"  ✗ {message}", err=True)
    if report.errors:
        raise typer.Exit(code=1)


@chat_app.command("ask")
def chat_ask(
    question: Annotated[str, typer.Argument(help="Question posée")],
    document: Annotated[
        int | None, typer.Option("--document", help="Limite la réponse à ce document")
    ] = None,
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Estime sans appeler le LLM")] = False,
) -> None:
    """Répond à partir des clauses/champs d'un document, ou des articles de loi (sans document)."""
    use_case = build_ask_question(load_settings())
    try:
        if dry_run:
            typer.echo(_format_chat_plan(use_case.plan(question, document_id=document)))
        else:
            typer.echo(_format_chat_answer(use_case.execute(question, document_id=document)))
    except EticsError as error:
        raise _fail(error) from error


def _format_chat_plan(plan: ChatPlan) -> str:
    return (
        f"[dry-run] modèle={plan.model_id} appels={plan.nb_calls} "
        f"(déjà en cache : {plan.nb_cached}) jetons d'entrée estimés≈{plan.estimated_prompt_tokens}"
    )


def _format_chat_answer(answer: ChatAnswer) -> str:
    lines = [answer.answer]
    if answer.citations:
        lines.append("Sources : " + ", ".join(f"{c.kind}:{c.id}" for c in answer.citations))
    return "\n".join(lines)
