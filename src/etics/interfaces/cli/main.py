"""Interface en ligne de commande (Typer) : appelle les cas d'usage, sans logique métier."""

import dataclasses
import json
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any

import typer

from etics.application.dto import ContractExtraction, ExtractionPlan, IngestReport, IngestStatus
from etics.application.legal import LegalLoadReport
from etics.container import (
    build_ingest_folder,
    build_inspect_document,
    build_load_legal_reference,
    build_preview_extraction,
    build_search_legal_reference,
    load_settings,
)
from etics.domain.errors import EticsError
from etics.logging_config import configure_logging

app = typer.Typer(help="ETICS : contrats de travail → données structurées → clauses toxiques.")

reference_app = typer.Typer(help="Référentiel juridique (Code du travail) et recherche.")
app.add_typer(reference_app, name="reference")

FileArgument = Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="PDF, DOCX ou TXT")]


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
    if report.dry_run:
        lines.append(
            f"[dry-run] modèle={report.model_id} appels≤{report.nb_calls} "
            f"(déjà en cache : {report.nb_cached}) jetons d'entrée estimés≈"
            f"{report.estimated_prompt_tokens} — aucun appel effectué, base non consultée"
        )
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
