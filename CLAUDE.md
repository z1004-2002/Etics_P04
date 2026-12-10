# ETICS — mémoire du projet

Contrats de travail non structurés (PDF, DOCX, TXT) → données structurées → détection de clauses toxiques.
Cahier des charges complet (modules M0–M19, annexes A–C) : [docs/cahier_des_charges.md](docs/cahier_des_charges.md). **Il fait foi** ; ce fichier n'en est que le résumé opérationnel.

## Boucle de travail (un module à la fois)
Plan (≤ 3 questions) → réalisation du seul module en cours → `make check` vert → bilan avec « Comment tester à la main » → **STOP, attendre le « go »** → un commit Conventional Commits **après** le « go ».
Ordre : M0 → M11 (phase 1), puis après « phase 1 validée » : M12, M13, M14, M15, M16, M19, M18, M17.

## Architecture (Clean Architecture, `src/etics/`)
`domain` ← `application` ← `infrastructure` / `interfaces`. Les imports pointent vers l'intérieur.
- `domain` : bibliothèque standard uniquement (ni pydantic, ni SQLAlchemy, ni groq…).
- `application` : cas d'usage, ports (`typing.Protocol`), DTO (pydantic autorisé, sans E/S).
- `infrastructure` : adaptateurs (PostgreSQL, fichiers, Groq, Chroma, scikit-learn).
- `interfaces` : CLI Typer, API FastAPI ; n'importent l'infrastructure que via `container.py`.
- `container.py` : seul endroit qui instancie des adaptateurs concrets (injection par constructeur) ; la CLI/API y prennent aussi les `Settings` via `load_settings()`.
- Appliqué par import-linter (`pyproject.toml`) ; `lint-imports` fait partie de `make check`.
- Le front (`frontend/`) est hors `src/etics` et ne parle qu'à l'API.

## Conventions
- Identifiants en anglais ; textes utilisateur et prompts en français ; tables SQL en français (traduction uniquement dans `infrastructure/persistence`).
- Typage complet (`mypy --strict`), objets-valeurs `@dataclass(frozen=True)`, fonctions courtes (≤ 3 params positionnels), pas de `print` (module `logging`), erreurs métier = sous-classes de `EticsError`, aucune exception avalée.
- Absence d'information = `None` + statut explicite, jamais une valeur devinée.
- Tests : AAA, un comportement par test ; faux adaptateurs dans `tests/fakes/` ; **aucun test automatique n'appelle un vrai LLM** ; tests réels marqués `integration`.
- Docstrings courtes en français sur l'API publique ; commentaires pour le « pourquoi ».

## Règles permanentes (à ne jamais enfreindre)
- Aucun seuil légal / SMIC / clé / URL en dur : tout vient d'une donnée de référence ou d'un paramètre ; sinon `TODO`.
- Le LLM n'écrit jamais le texte d'une clause, ne calcule rien, ne décide d'aucun statut de chiffrage.
- Anonymisation (M4) avant tout envoi à Groq, journal ou API ; identité du salarié jamais stockée.
- Vérité terrain = **étiquette de document** (dossier `toxique` / `non_toxique`), jamais une étiquette de clause ; aucune métrique de justesse au niveau clause.
- Splits par document, stratifiés, groupés par quasi-doublons ; jamais de few-shot issu de `dev`/`test`.
- Sobriété LLM : un appel par document, `--dry-run`, cache, plafonds `LLM_MAX_CALLS_PER_RUN` / `LLM_TOKEN_BUDGET`.
- `data/`, `.env` et tout contrat réel : ignorés par git, jamais copiés dans `tests/` (fixtures synthétiques).
- `README.md` évolutif : le mettre à jour à la fin de chaque module (avancement, commandes, configuration).
- Avant tout commit : vérifier `git status` (jamais `git add -A` à l'aveugle) ; `tests/unit/test_no_real_contract_in_tests.py` détecte une copie de contrat de `dataset/` dans `tests/`.
- Aucune dépendance ajoutée sans justification en une phrase.

## Disposition des données (écart assumé avec le cahier des charges)
- `dataset/toxique/` et `dataset/non_toxique/` : contrats (réels possibles), **ignorés par git** ; le nom du dossier parent donne `label_dataset` (`LABEL_FOLDERS`). Variable : `DATASET_DIR=dataset` (remplace `data/raw`).
- `legal/` : PDF du Code du travail pour M7/M14 (`LEGAL_PDF_DIR=legal`, remplace `data/legal`), contenu ignoré par git.
- `data/` : uniquement les artefacts générés (`processed/`, `chroma/`, `llm_cache/`).

## Commandes
- Environnement : `python3 -m venv .venv` + pip (uv absent), versions figées dans `requirements-lock.txt`.
- `make db-init` (M3) · `pytest -m integration` · `make install` · `make check` (ruff check, ruff format --check, mypy --strict, lint-imports, pytest `-m "not integration"`) · `make test` · `make lint` · `make format`.
- `make api` (port 8001) · `make openapi` (`docs/openapi.json`) · `make ui` (front branché, port 8080) · `make demo` (pipeline sur corpus synthétique, base dédiée, port 8081, M17).

## État
- Phase 1 validée (M0–M11). M12 réalisé (prompt `extraction_v2` à écrire après la première mesure d'exactitude par l'équipe). M13 réalisé : `etics dataset report|dedupe|shortcuts`, `etics review export|import`, split refusé si un groupe fuit. M14 réalisé : valeurs de référence sourcées (`sql/seed_reference_values.sql`), `etics recompute-ratios` (sélection par date testée unitairement, jamais de valeur devinée), `etics reference sample|accuracy`.
- M15 réalisé : IC95 % par bootstrap, export CSV/graphiques, journal des jetons. Détection et évaluation réelles terminées sur `dev` (9 combinaisons méthode/modèle, `data/evaluation/dev/`) et sur `test` (`etics evaluate --split test --confirm-test`, méthode `llm_rag_fewshot/openai/gpt-oss-120b`, seuil 85, 20/20 documents, 274 appels LLM : précision 1,00, rappel 0,40, F1 0,57, ROC-AUC 0,91 ; voir `data/evaluation/test/`). Méthode de production choisie pour son explicabilité (citations juridiques vérifiables), pas pour le F1 maximal sur `dev` : ADR 0004.
- M16 réalisé : API étendue (filtres, tri, désaccords, stats, export CSV) d'après l'export du front.
- M19 réalisé : `AskQuestion`, `POST /api/v1/chat`, `etics chat ask`. Référentiel juridique réel chargé (`etics reference load`, 1006 articles, Livre I+II du code du travail) : portée « droit » testable en réel.
- M18 réalisé : `frontend/app/` branché sur l'API, `make ui` (port 8080), test de fumée et test de contrat (`tests/unit/interfaces/test_ui_app.py`, `test_api_contract.py`), correction de clause testée de bout en bout (front → API → base).
- M17 en cours : `make demo` fait ; tableau de résultats sur données réelles fait (voir M15) ; ADR 0004 fait. Reste : schémas finaux (`docs/architecture/`), liste d'améliorations, README final (avancement M15 ajouté, mais relire la section M17 une fois les deux derniers points faits).
- Bug mémoire corrigé (M7) : `FileTextExtractor._read_pdf` lisait tout `pdfplumber.open` en un bloc, ce qui saturait la RAM sur un PDF de plusieurs milliers de pages (OOM-killed à ~13 Go) ; relecture par lots de 200 pages, RSS borné (~700 Mo quel que soit la taille du PDF).
- M15/M16/M18/M19 et le correctif mémoire sont commités. Prochain : finir M17 (schémas, liste d'améliorations, README final).
