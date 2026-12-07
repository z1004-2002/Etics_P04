"""Démonstration reproductible (M17) : pipeline complet sur un petit corpus synthétique.

Ne touche jamais la base, le cache LLM, Chroma ou le dataset réels configurés dans `.env` :
tout tourne dans une base et des répertoires dédiés à la démo, dérivés de la configuration
réelle (même hôte/identifiants PostgreSQL, nom de base suffixé `_demo`). Reproductible sans
clé Groq (bascule sur `LLM_BACKEND=stub`) ; utilise la vraie clé si elle est présente, avec un
plafond d'appels resserré.
"""

import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlsplit, urlunsplit

import psycopg
from tests.fixtures.pdf_builder import build_pdf, write_synthetic_legal_pdf

from etics.infrastructure.config import Settings

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("demo")

REPO_ROOT = Path(__file__).resolve().parent.parent
DEMO_DATASET_DIR = REPO_ROOT / "demo" / "dataset"
DEMO_LEGAL_DIR = REPO_ROOT / "demo" / "legal"
DEMO_DATA_DIR = REPO_ROOT / "data_demo"
BIN = Path(sys.executable).parent
ETICS = str(BIN / "etics")
UVICORN = str(BIN / "uvicorn")
# Port distinct de `make ui` (8000) : la démo doit pouvoir tourner même si l'API réelle
# est déjà lancée sur la même machine.
DEMO_PORT = "8081"


class DemoContract(NamedTuple):
    employer: str
    poste: str
    salaire: int
    essai_mois: int
    clause_kind: str
    clause_text: str


# Six clauses distinctes par étiquette (jamais la même, au-delà du nom de l'employeur) :
# sinon `etics dataset dedupe` les regroupe en un seul quasi-doublon et le split dégénère
# (un groupe entier part dans un seul jeu). Les types reprennent `type_clause` (Annexe A.1).
TOXIC_CONTRACTS = (
    DemoContract(
        "Alpha SARL",
        "developpeur",
        2200,
        2,
        "non_concurrence",
        "Pendant 24 mois apres la rupture du contrat, le salarie s'interdit de travailler "
        "pour tout concurrent sur le territoire national, sans contrepartie financiere.",
    ),
    DemoContract(
        "Beta SAS",
        "technicien de maintenance",
        1900,
        3,
        "mobilite",
        "L'employeur peut modifier unilateralement le lieu de travail du salarie sur "
        "l'ensemble du territoire, sans delai de prevenance ni accord prealable.",
    ),
    DemoContract(
        "Gamma SA",
        "assistant commercial",
        1750,
        1,
        "dedit_formation",
        "En cas de depart avant trois ans, le salarie rembourse l'integralite des frais de "
        "formation suivie, y compris apres une seule journee de travail.",
    ),
    DemoContract(
        "Delta SAS",
        "comptable",
        2100,
        2,
        "confidentialite",
        "Le salarie s'engage a ne jamais divulguer aucune information relative a "
        "l'entreprise, sans limite de duree, y compris apres la rupture du contrat.",
    ),
    DemoContract(
        "Epsilon EURL",
        "graphiste",
        1850,
        2,
        "exclusivite",
        "Le salarie s'interdit toute activite annexe, remuneree ou non, meme sans lien "
        "avec l'entreprise et meme en dehors de son temps de travail.",
    ),
    DemoContract(
        "Zeta SAS",
        "chef de projet",
        2600,
        3,
        "forfait",
        "Le salarie est en forfait annuel en jours, sans aucun suivi de la charge de "
        "travail ni garantie de repos quotidien ou hebdomadaire.",
    ),
)
CLEAN_CONTRACTS = (
    DemoContract(
        "Omega SARL",
        "developpeur",
        2200,
        2,
        "non_concurrence",
        "Pendant six mois apres la rupture du contrat, dans un rayon de 50 km du lieu de "
        "travail, en contrepartie d'une indemnite mensuelle egale a 30 % du dernier salaire.",
    ),
    DemoContract(
        "Sigma SAS",
        "technicien de maintenance",
        1900,
        3,
        "mobilite",
        "En cas de mutation, l'employeur informe le salarie au moins deux mois a l'avance "
        "et limite le changement de lieu de travail a la meme region.",
    ),
    DemoContract(
        "Theta SA",
        "assistant commercial",
        1750,
        1,
        "dedit_formation",
        "Le remboursement des frais de formation est degressif sur trois ans et nul "
        "au-dela, proportionnel a la duree de presence du salarie apres la formation.",
    ),
    DemoContract(
        "Iota SAS",
        "comptable",
        2100,
        2,
        "confidentialite",
        "Le salarie s'engage a ne pas divulguer les informations confidentielles de "
        "l'entreprise pendant une duree de deux ans a compter de la rupture du contrat.",
    ),
    DemoContract(
        "Kappa EURL",
        "graphiste",
        1850,
        2,
        "exclusivite",
        "Le salarie peut exercer une activite annexe, remuneree ou non, sous reserve "
        "qu'elle ne soit pas en concurrence avec l'activite de l'entreprise.",
    ),
    DemoContract(
        "Lambda SAS",
        "chef de projet",
        2600,
        3,
        "forfait",
        "Le salarie est en forfait annuel en jours ; un entretien annuel verifie la charge "
        "de travail et le respect des temps de repos quotidien et hebdomadaire.",
    ),
)


def _contract_pdf(contract: DemoContract) -> bytes:
    header = f"{contract.employer} - Contrat de travail"
    pages = (
        (
            header,
            "CONTRAT DE TRAVAIL A DUREE INDETERMINEE",
            f"Entre la societe {contract.employer} et le salarie.",
            "Article 1 - Fonctions",
            f"Le salarie est engage en qualite de {contract.poste}.",
            "Article 2 - Remuneration",
            f"Le salaire mensuel brut est de {contract.salaire} euros pour 35 heures par semaine.",
            "Article 3 - Periode d'essai",
            f"La periode d'essai est de {contract.essai_mois} mois.",
            "Page 1 / 2",
        ),
        (
            header,
            f"Article 4 - Clause de {contract.clause_kind.replace('_', ' ')}",
            contract.clause_text,
            "Page 2 / 2",
        ),
    )
    return build_pdf(pages)


def write_demo_dataset() -> None:
    """Écrit un petit corpus toxique/non_toxique varié (jamais commité, voir `.gitignore`)."""
    for label, contracts in (("toxique", TOXIC_CONTRACTS), ("non_toxique", CLEAN_CONTRACTS)):
        folder = DEMO_DATASET_DIR / label
        folder.mkdir(parents=True, exist_ok=True)
        for contract in contracts:
            pdf = _contract_pdf(contract)
            (folder / f"contrat_{contract.clause_kind}.pdf").write_bytes(pdf)


def write_demo_legal() -> None:
    DEMO_LEGAL_DIR.mkdir(parents=True, exist_ok=True)
    write_synthetic_legal_pdf(DEMO_LEGAL_DIR / "code_synthetique.pdf")


def demo_database_url(real_url: str) -> str:
    parts = urlsplit(real_url)
    name = parts.path.lstrip("/") or "etics"
    return urlunsplit(parts._replace(path="/" + name + "_demo"))


def ensure_database(demo_url: str) -> None:
    parts = urlsplit(demo_url)
    name = parts.path.lstrip("/")
    admin_url = urlunsplit(parts._replace(path="/postgres"))
    conn = psycopg.connect(admin_url, autocommit=True)
    try:
        conn.execute(f'CREATE DATABASE "{name}"')
        logger.info("Base de démo créée : %s", name)
    except psycopg.errors.DuplicateDatabase:
        logger.info("Base de démo déjà présente : %s", name)
    finally:
        conn.close()


def demo_env(real: Settings, demo_url: str) -> dict[str, str]:
    env = dict(os.environ)
    env.update(
        {
            "DATABASE_URL": demo_url,
            "DATASET_DIR": str(DEMO_DATASET_DIR),
            "LEGAL_PDF_DIR": str(DEMO_LEGAL_DIR),
            "DATA_DIR": str(DEMO_DATA_DIR),
            "LLM_CACHE_DIR": str(DEMO_DATA_DIR / "llm_cache"),
            "CHROMA_PATH": str(DEMO_DATA_DIR / "chroma"),
            "CLASSIFIER_MODEL_PATH": str(DEMO_DATA_DIR / "models" / "document_classifier.joblib"),
            "SPLIT_TRAIN_PCT": "60",
            "SPLIT_DEV_PCT": "20",
            "SPLIT_TEST_PCT": "20",
            "LLM_MAX_CALLS_PER_RUN": "80",
        }
    )
    if real.groq_api_key:
        env["LLM_BACKEND"] = "groq"
        logger.info("Clé Groq détectée : la démo fait de vrais appels (plafonnés à 80).")
    else:
        env["LLM_BACKEND"] = "stub"
        logger.info("Pas de clé Groq : la démo tourne hors ligne (LLM_BACKEND=stub).")
    return env


def run(args: list[str], env: dict[str, str]) -> None:
    logger.info("\n$ %s", " ".join(args))
    subprocess.run(args, check=True, cwd=REPO_ROOT, env=env)


def main() -> None:
    real = Settings()
    if not real.database_url:
        raise SystemExit("DATABASE_URL n'est pas défini (voir .env.example).")
    demo_url = demo_database_url(real.database_url)
    ensure_database(demo_url)
    env = demo_env(real, demo_url)

    logger.info("Génération du corpus synthétique (demo/dataset, demo/legal)…")
    write_demo_dataset()
    write_demo_legal()

    run([sys.executable, "-m", "etics.infrastructure.persistence.database"], env)
    run([ETICS, "ingest", str(DEMO_DATASET_DIR)], env)
    run([ETICS, "dataset", "report"], env)
    run([ETICS, "dataset", "dedupe"], env)
    run([ETICS, "dataset", "split"], env)
    run([ETICS, "train-classifier"], env)
    for method in ("rules", "embeddings", "llm_zero", "llm_rag_fewshot"):
        run([ETICS, "detect", "--method", method, "--split", "dev"], env)
    run([ETICS, "evaluate", "--split", "dev"], env)
    run([ETICS, "load-warehouse"], env)
    run([ETICS, "reference", "load"], env)

    logger.info("\nDémo chargée. Lancement du front sur http://localhost:%s.", DEMO_PORT)
    os.execvpe(
        UVICORN,
        [
            UVICORN,
            "--factory",
            "etics.interfaces.api.ui_app:create_ui_app",
            "--port",
            DEMO_PORT,
        ],
        env,
    )


if __name__ == "__main__":
    main()
