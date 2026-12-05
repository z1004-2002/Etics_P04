"""Générateur de PDF synthétiques (texte uniquement) pour les tests ; aucune donnée réelle."""

from collections.abc import Sequence
from pathlib import Path

PAGE_HEIGHT = 842
LEFT_MARGIN = 56
LINE_HEIGHT = 16
FIRST_LINE_Y = 790

SYNTHETIC_CONTRACT_PAGES: tuple[tuple[str, ...], ...] = (
    (
        "ACME Conseil SAS - Contrat de travail",
        "CONTRAT DE TRAVAIL A DUREE INDETERMINEE",
        "Entre la societe ACME Conseil SAS, representee par Madame Claire Martin,",
        "et Monsieur Paul Durand, joignable au 06 12 34 56 78 ou paul.durand@example.org.",
        "Article 1 - Fonctions",
        "Le salarie est engage en qualite de developpeur. Il exercera ses fonc-",
        "tions au siege de la societe.",
        "Page 1 / 2",
    ),
    (
        "ACME Conseil SAS - Contrat de travail",
        "Article 2 - Remuneration",
        "Le salaire mensuel brut est de 2 000 euros pour 35 heures par semaine.",
        "Le virement est effectue sur le compte FR76 3000 6000 0112 3456 7890 189.",
        "Article 3 - Periode d'essai",
        "La periode d'essai est de quatre mois.",
        "Page 2 / 2",
    ),
)


def _contract_pages(employer: str, salary: str, trial: str) -> tuple[tuple[str, ...], ...]:
    header = f"{employer} - Contrat de travail"
    return (
        (
            header,
            "CONTRAT DE TRAVAIL",
            f"Entre la societe {employer} et le salarie.",
            "Article 1 - Fonctions",
            "Le salarie exerce les fonctions de technicien.",
            "Page 1 / 2",
        ),
        (
            header,
            "Article 2 - Remuneration",
            salary,
            "Article 3 - Periode d'essai",
            trial,
            "Page 2 / 2",
        ),
    )


SYNTHETIC_FOLDER_CONTRACTS: dict[str, tuple[tuple[str, ...], ...]] = {
    "toxique/contrat_a.pdf": _contract_pages(
        "Alpha SARL", "Le salaire est fixe a 1 500 euros par mois.", "Essai de six mois."
    ),
    "toxique/contrat_b.pdf": _contract_pages(
        "Beta SAS", "Le salaire depend des objectifs fixes unilateralement.", "Essai de trois mois."
    ),
    "non_toxique/contrat_c.pdf": _contract_pages(
        "Gamma SA", "Le salaire est de 2 200 euros brut par mois.", "Essai de deux mois."
    ),
}


def write_synthetic_folder(root: Path) -> Path:
    """Crée `toxique/` et `non_toxique/` avec trois contrats synthétiques distincts."""
    for relative, pages in SYNTHETIC_FOLDER_CONTRACTS.items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(build_pdf(pages))
    return root


def _escape(text: str) -> bytes:
    raw = text.encode("cp1252", errors="replace")
    return raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _content_stream(lines: Sequence[str]) -> bytes:
    parts = [b"BT /F1 11 Tf"]
    for index, line in enumerate(lines):
        y = FIRST_LINE_Y - index * LINE_HEIGHT
        parts.append(b"1 0 0 1 %d %d Tm (" % (LEFT_MARGIN, y) + _escape(line) + b") Tj")
    parts.append(b"ET")
    return b"\n".join(parts)


def build_pdf(pages: Sequence[Sequence[str]]) -> bytes:
    """PDF valide ; une page sans ligne produit une page blanche (sans texte)."""
    page_ids = [4 + 2 * i for i in range(len(pages))]
    objects: dict[int, bytes] = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: b"<< /Type /Pages /Kids [%s] /Count %d >>"
        % (b" ".join(b"%d 0 R" % i for i in page_ids), len(pages)),
        3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    }
    for page_id, lines in zip(page_ids, pages, strict=True):
        stream = _content_stream(lines)
        objects[page_id] = (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 %d] /Resources << /Font << /F1 3 0 R"
            b" >> >> /Contents %d 0 R >>" % (PAGE_HEIGHT, page_id + 1)
        )
        objects[page_id + 1] = b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"
    body = bytearray(b"%PDF-1.4\n")
    offsets: dict[int, int] = {}
    for number in sorted(objects):
        offsets[number] = len(body)
        body += b"%d 0 obj\n" % number + objects[number] + b"\nendobj\n"
    xref_at = len(body)
    body += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for number in sorted(objects):
        body += b"%010d 00000 n \n" % offsets[number]
    body += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1,
        xref_at,
    )
    return bytes(body)


SYNTHETIC_LEGAL_PAGES: tuple[tuple[str, ...], ...] = (
    (
        "Code synthetique - Version en vigueur au 1er janvier 2024",
        "Livre II : Texte de test",
        "Titre II : Chapitre de test",
        "Article L1221-1",
        "(synthetique) Premier article de test sur le contrat.",
        "Article L1221-19",
        "(synthetique) Article de test sur la periode d'essai du contrat.",
        "Page 1 / 3",
    ),
    (
        "Code synthetique - Version en vigueur au 1er janvier 2024",
        "Article L1221-20",
        "(synthetique) Article de test sur le renouvellement de la periode d'essai.",
        "Article R1234-2",
        "(synthetique) Article de test sur l'indemnite de licenciement.",
        "Article D3141-3",
        "(synthetique) Article de test sur les conges payes.",
        "Page 2 / 3",
    ),
    (
        "Code synthetique - Version en vigueur au 1er janvier 2024",
        "Table des matieres de test, sans aucun article.",
        "Page 3 / 3",
    ),
)


def write_synthetic_legal_pdf(path: Path) -> Path:
    """PDF de 5 articles (3 pages, dont une sans article) pour tester le parseur."""
    path.write_bytes(build_pdf(SYNTHETIC_LEGAL_PAGES))
    return path


def write_synthetic_contract(path: Path) -> Path:
    path.write_bytes(build_pdf(SYNTHETIC_CONTRACT_PAGES))
    return path


if __name__ == "__main__":
    write_synthetic_contract(Path(__file__).parent / "contrat_cdi_synthetique.pdf")
    write_synthetic_folder(Path(__file__).parent)
