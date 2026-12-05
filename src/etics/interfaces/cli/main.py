"""Interface en ligne de commande (Typer) : appelle les cas d'usage, sans logique métier."""

from pathlib import Path
from typing import Annotated

import typer

from etics.application.errors import TextExtractionError
from etics.container import build_inspect_document, load_settings
from etics.logging_config import configure_logging

app = typer.Typer(help="ETICS : contrats de travail → données structurées → clauses toxiques.")


@app.callback()
def main() -> None:
    """Point d'entrée commun : configure le logging."""
    configure_logging(load_settings().log_level)


@app.command()
def inspect(
    file: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="PDF, DOCX ou TXT")],
) -> None:
    """Affiche les paragraphes numérotés (texte anonymisé) tels que le LLM les recevrait."""
    try:
        report = build_inspect_document(load_settings()).execute(file)
    except TextExtractionError as error:
        typer.echo(f"Erreur : {error}", err=True)
        raise typer.Exit(code=1) from error
    typer.echo(
        f"sha256={report.sha256} format={report.file_format} pages={report.nb_pages} "
        f"ocr={report.ocr_used} paragraphes={len(report.paragraphs)}"
    )
    for paragraph in report.paragraphs:
        typer.echo(f"[{paragraph.paragraph_id}] {paragraph.text}")
