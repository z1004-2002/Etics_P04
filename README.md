# ETICS

Transformer des **contrats de travail non structurés** (PDF, DOCX, TXT) en **données structurées**, puis **détecter les clauses toxiques**.
M2 EID2, Université Sorbonne Paris Nord.

> Ce README évolue avec le projet : il est mis à jour à la fin de chaque module (voir « Avancement »).
> Le cahier des charges complet est dans [docs/cahier_des_charges.md](docs/cahier_des_charges.md).

## Installation

Prérequis : Python ≥ 3.11, `make`, git.

```bash
make install   # crée .venv, installe le projet, les outils de développement et le pilote PostgreSQL
make check     # ruff + mypy --strict + import-linter + pytest (hors tests d'intégration)
```

Les versions résolues sont figées dans `requirements-lock.txt`.

## Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `src/etics/domain` | entités, objets-valeurs, services métier purs (bibliothèque standard uniquement) |
| `src/etics/application` | cas d'usage, ports (`Protocol`), DTO |
| `src/etics/infrastructure` | adaptateurs (PostgreSQL, fichiers, Groq, Chroma, scikit-learn) |
| `src/etics/interfaces` | CLI (Typer) et API (FastAPI) |
| `src/etics/container.py` | composition root : seul endroit qui instancie les adaptateurs |
| `tests/` | `unit/`, `integration/`, `fakes/`, `fixtures/` (contrats synthétiques uniquement) |
| `sql/`, `prompts/` | schémas SQL, prompts versionnés |
| `frontend/` | interface conçue avec Claude Design (hors `src/etics`) |
| `dataset/` | **vos contrats** : `toxique/` et `non_toxique/` (ignoré par git) |
| `legal/` | PDF du Code du travail (ignoré par git) |
| `data/` | fichiers générés : `processed/`, `chroma/`, `llm_cache/` (ignoré par git) |

Règle de dépendance (vérifiée par `lint-imports`) : `domain` ← `application` ← `infrastructure` / `interfaces`.

## Configuration

Copier `.env.example` vers `.env` (ignoré par git) et renseigner `DATABASE_URL` et `GROQ_API_KEY`. Les paramètres sont lus par `etics.infrastructure.config.Settings`.
Les contrats sont lus dans `DATASET_DIR` (défaut `dataset`), le nom du dossier parent donnant l'étiquette `label_dataset`.

## Commandes

| Commande | Rôle | Disponible depuis |
|---|---|---|
| `make install` / `make check` / `make test` / `make format` | environnement et qualité | M0 |
| `make db-init` | créer les 6 tables et la vue (idempotent, ne supprime rien) | M3 |
| `pytest -m integration` | tests PostgreSQL (schéma temporaire ; ignorés sans `DATABASE_URL`) | M3 |
| `etics inspect <fichier>` | affiche les paragraphes numérotés (texte anonymisé) | M4 |
| `etics extract <fichier> [--dry-run]` | extraction LLM (clauses + champs), sans base | M5 |
| `etics ingest <dossier> [--dry-run]` | ingestion complète : l'étiquette est le dossier parent ; rapport (acceptés, rejetés + motifs) | M6 |
| `etics reference load [--folder] [--version-date]` | analyse les PDF du Code du travail (`legal/`), enregistre et indexe les articles | M7 |
| `etics reference search "<texte>" [--limit]` | recherche sémantique dans les articles indexés | M7 |
| `etics detect`, `etics train-classifier`, `etics evaluate` | détection et évaluation | M8–M9 |
| `make api`, `make openapi` | API HTTP | M10 |

## Avancement

| Module | Contenu | État |
|---|---|---|
| M0 | socle du dépôt | fait |
| M1 | domaine | fait |
| M2 | ports, DTO, `IngestDocument` | fait |
| M3 | persistance PostgreSQL | fait |
| M4 | extraction PDF/DOCX/TXT, nettoyage, anonymisation, paragraphes, `etics inspect` | fait |
| M5 | client Groq (cache, 429, plafonds), extraction LLM validée par le code, `etics extract` | fait |
| M6 | contrôles qualité, ingestion de dossier, étiquette = dossier parent, `etics ingest` | fait |
| M7 | référentiel juridique (parseur d'articles, Chroma, e5), `etics reference` | fait |
| M8–M11 | détection, évaluation, API, documentation | à venir |

## Extraction et anonymisation (M4)

- Formats : PDF (pdfplumber), DOCX (python-docx), TXT. L'OCR Tesseract (`fra+eng`) est optionnel (`OCR_ENABLED=true`) et ne s'applique qu'aux pages sans texte.
- Nettoyage limité à : lignes répétées en tête/pied de page, mots coupés par un tiret, espaces, regroupement en paragraphes.
- Anonymisation par expressions régulières : e-mails, téléphones français, IBAN, numéros de sécurité sociale, noms précédés d'une civilité. **Non couverts** : adresses postales, dates de naissance, noms sans civilité.

## Extraction par LLM (M5)

- Le LLM reçoit **uniquement** le texte anonymisé, en paragraphes numérotés ; il renvoie des listes d'identifiants (`P4`, `P5`) et des champs avec citation exacte. Le texte des clauses est reconstruit par le code ; salaire, taux horaire et statut de chiffrage sont calculés par le code.
- Validation par le code : schéma, paragraphes existants, citation retrouvée dans le texte, plausibilité ; une réparation, sinon rejet motivé.
- Sobriété : un appel par document (par morceaux si très long), cache disque (`LLM_CACHE_DIR`), plafonds `LLM_MAX_CALLS_PER_RUN` / `LLM_TOKEN_BUDGET`, limiteur `GROQ_TOKENS_PER_MINUTE`, journal des jetons `token_usage.jsonl` (sans texte de contrat). Toujours commencer par `--dry-run`.
- Prompt versionné : `prompts/extraction_v1.md`. Modèle : `GROQ_MODEL_INGESTION` (ex. `llama-3.1-8b-instant`). Clé : `GROQ_API_KEY` dans `.env`.
- `GROQ_STRUCTURED_MODE` : `json_object` (défaut, JSON libre, schéma injecté dans le prompt ; pour `llama-3.1-8b-instant`) ou `json_schema` (sortie contrainte, modèles qui le supportent). Dans les deux cas, c'est la validation du code qui fait foi.

## Référentiel juridique (M7)

Déposer les PDF du Code du travail dans `legal/` (ignoré par git), puis :

```bash
etics reference load --version-date 2024-01-01   # la date n'est utilisée que si le PDF n'en indique pas
etics reference search "période d'essai"
```

Le parseur repère chaque article par son numéro (`L1221-1`, `R1234-2`, `D3141-3`), garde le texte tel qu'écrit dans le PDF, lit la hiérarchie et la date de version quand elles sont lisibles. Le rapport signale les pages sans article, les articles vides et les doublons. Relancer ne crée aucun doublon (clé : numéro + version). La recherche utilise `intfloat/multilingual-e5-base` (téléchargé une fois, environ 1 Go) et ChromaDB (`CHROMA_PATH`). Les valeurs de référence (SMIC…) se saisissent dans `sql/seed_reference_values.sql`, qui ne contient volontairement aucune valeur.

## Ingestion d'un dossier (M6)

- `dataset/toxique/` et `dataset/non_toxique/` : le nom du dossier parent donne `label_dataset` (`LABEL_FOLDERS`, stocké avec `label_source = dossier`). Dossier inconnu : étiquette vide et avertissement.
- Un même `sha256` dans les deux dossiers : rejet bloquant. Relancer ne crée aucun doublon.
- Contrôles qualité (`config/quality.yaml`) : champs manquants et mentions obligatoires par type de contrat (**listes vides tant que l'équipe ne les renseigne pas**), valeurs hors plage et citations introuvables (bloquants : le document n'est pas chargé), complétude. Les rejets sont dans le rapport affiché ; seuls les documents acceptés écrivent dans `controle_qualite`.
- Plafond LLM atteint : arrêt propre, fichiers restants « non traité ».
- `LLM_BACKEND=stub` : client hors ligne, une clause par « Article », aucun champ. Sert à tester le flux ; ne donne pas de résultats exploitables.

## Garde-fous

- Étiquette de vérité terrain **au niveau du document** uniquement (dossier du contrat), jamais au niveau clause.
- Anonymisation avant tout envoi à un LLM, aux journaux ou à l'API.
- Le LLM n'écrit jamais le texte d'une clause et ne calcule rien.
- Aucun seuil légal en dur : tout vient d'une donnée de référence sourcée ou d'un paramètre.
- `data/`, `dataset/`, `legal/` et `.env` ne sont jamais commités.

## Aperçu visuel du front (sans API)

`make ui` sert les écrans de l'export Claude Design (`frontend/design/`, jamais modifié) tels quels, avec leur propre navigation, sur http://localhost:8080 (`/` = liste des documents ; `Desaccords.dc.html`, `Metriques.dc.html`, `DroitTravail.dc.html`, `Import.dc.html`, `BaseDonnees.dc.html`…). Les données affichées sont celles de la maquette : le branchement à `/api/v1` viendra avec M10 et M18.

### Analyse d'un nouveau document

La page Import de l'aperçu (`make ui`) analyse un fichier déposé : `POST /upload` le range dans `dataset/new` (`DATASET_DIR` + `NEW_DOCUMENTS_SUBDIR`, taille maximale `UPLOAD_MAX_MB`) pour que l'analyse puisse le lire, puis `POST /analyze` lance l'ingestion (texte anonymisé → extraction par le LLM → contrôle qualité → chargement en base). Il faut `DATABASE_URL`, `GROQ_API_KEY` et un modèle disponible (`LLM_BACKEND=stub` pour essayer sans Groq). Un contenu identique n'est ni dupliqué ni réanalysé ; étiquette `NULL` (dossier parent inconnu). La détection de toxicité (M8) n'existe pas encore : l'analyse produit clauses, champs du contrat et contrôles qualité. Le mode « Simulation » contrôle le format et la taille sans rien écrire.
