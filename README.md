# ETICS

Transformer des **contrats de travail non structurés** (PDF, DOCX, TXT) en **données structurées**, puis **détecter les clauses toxiques**.
M2 EID2, Université Sorbonne Paris Nord.

> Ce README évolue avec le projet : il est mis à jour à la fin de chaque module (voir « Avancement »).
> Le cahier des charges complet est dans [docs/cahier_des_charges.md](docs/cahier_des_charges.md).

## Installation

Prérequis : Python ≥ 3.11, `make`, git.

```bash
make install   # crée .venv, installe le projet, les outils de développement, PostgreSQL, e5/Chroma et scikit-learn
make check     # ruff + mypy --strict + import-linter + pytest (hors tests d'intégration)
```

Les versions résolues sont figées dans `requirements-lock.txt`.

### Premier parcours (sans base ni clé Groq)

```bash
make install && make check
.venv/bin/etics ingest tests/fixtures --dry-run   # liste les fichiers, estime les appels, n'appelle rien
```

Pour un parcours complet : `cp .env.example .env` (renseigner `DATABASE_URL`, `GROQ_API_KEY`, ou `LLM_BACKEND=stub`), puis `make db-init`, `etics ingest dataset --dry-run`, `etics ingest dataset`, `etics dataset split`, `etics detect …`, `etics evaluate --split dev`, `etics load-warehouse`, `make api`.

## Documentation

- [docs/api.md](docs/api.md) : guide de l'API pour le front ; [docs/openapi.json](docs/openapi.json) : contrat.
- [docs/adr/](docs/adr/) : décisions d'architecture (Clean Architecture, ingestion LLM avec garde-fous, table de toxicité unique, choix de la méthode de détection retenue en production).
- [docs/architecture/](docs/architecture/) : schémas finaux (couches, flux d'ingestion, modèle de données BD et entrepôt).
- [docs/ameliorations_futures.md](docs/ameliorations_futures.md) : limites connues et réglages non calibrés.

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
| `etics extraction sample [--n 20] [--seed] [--output] [--force]` | écrit la feuille CSV de vérification manuelle de l'extraction (`DATA_DIR/verification/`) | M12 |
| `etics extraction accuracy <csv>` | exactitude par champ sur les lignes vérifiées | M12 |
| `etics reference load [--folder] [--version-date]` | analyse les PDF du Code du travail (`legal/`), enregistre et indexe les articles | M7 |
| `etics reference search "<texte>" [--limit]` | recherche sémantique dans les articles indexés | M7 |
| `etics reference sample [--n 20] [--seed] [--output] [--force]` | écrit la feuille de vérification manuelle d'un échantillon d'articles chargés | M14 |
| `etics reference accuracy <csv>` | conformité du texte extrait sur les lignes vérifiées (même mesure que M12) | M14 |
| `etics recompute-ratios` | recalcule `ratio_smic` selon la valeur SMIC sourcée en vigueur à la date du contrat | M14 |
| `etics dataset split [--seed]` | découpage 80/10/10 par document, stratifié par dossier, groupé par quasi-doublons (refusé si un groupe fuit) | M8, M13 |
| `etics dataset report` | documents par classe, origine, type de contrat ; alerte bloquante si un groupe est dans les deux dossiers | M13 |
| `etics dataset dedupe` | détecte les quasi-doublons, écrit `group_id` ; code retour 1 si un groupe fuit entre dossiers | M13 |
| `etics dataset shortcuts` | classifieur de référence (longueur, origine, type) : alerte si le dossier se devine sans lire le contrat | M13 |
| `etics review export [--n 50] [--seed] [--output] [--force]` | exporte des clauses signalées à relire (CSV, sans étiquette de dossier) | M13 |
| `etics review import <csv> [--annotator]` | réimporte les corrections (`annotation`, `is_gold`), sans écrasement | M13 |
| `etics chat ask "<question>" [--document ID] [--dry-run]` | chatbot ancré (document ou droit du travail), citations vérifiées | M19 |
| `etics detect --method … --split … [--dry-run] [--max-clauses N]` | détection (règles, embeddings, LLM) sur un seul split | M8 |
| `etics train-classifier` | entraîne le classifieur de niveau 2 sur `train` uniquement | M8 |
| `etics load-warehouse` | recharge l'entrepôt en étoile (schéma `dwh`) depuis la base | M9 |
| `etics evaluate --split dev\|test [--confirm-test]` | métriques au niveau document, seuil choisi sur `dev` | M9 |
| `make api` | API HTTP FastAPI sur http://localhost:8001 (`/docs` = Swagger) | M10 |
| `make openapi` | exporte le contrat dans `docs/openapi.json` | M10 |
| `make ui` | API + front branché (`frontend/app/`) sur http://localhost:8080, même origine | M18 |
| `make demo` | pipeline complet sur corpus synthétique, base dédiée, puis `make ui` | M17 |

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
| M8 | découpage provisoire, détection niveaux 1 à 3, `etics detect`, `etics train-classifier` | fait |
| M9 | évaluation au niveau document, entrepôt, `etics evaluate`, `etics load-warehouse` | fait |
| M10 | API HTTP `/api/v1` (documents, clauses, verdict, relecture, métriques, import) | fait |
| M11 | documentation (README, `docs/api.md`, ADR) | fait |
| M12 | calibrage de l'extraction : rapport qualité agrégé, feuille de vérification manuelle, exactitude par champ | fait (prompt v2 après première mesure) |
| M13 | étiquettes, quasi-doublons, découpage groupé, contrôle de raccourcis, relecture facultative | fait |
| M14 | référentiel juridique complet, valeurs de référence sourcées, `etics recompute-ratios` | fait |
| M15 | évaluation réelle : IC95 % bootstrap, export CSV/graphiques, journal des jetons ; `dev` (9 combinaisons méthode/modèle) et `test` (confirmation unique) exécutés | fait |
| M16 | API étendue (filtres, tri, désaccords, stats, export CSV) d'après l'export du front (`frontend/design/`) | fait |
| M19 | Chatbot ancré (`AskQuestion`, `POST /api/v1/chat`, `etics chat ask`), citations vérifiées par le code | fait |
| M18 | Front branché sur l'API (`frontend/app/`), `make ui` sur http://localhost:8080, test de fumée et test de contrat | fait |
| M17 | `make demo` ; tableau de résultats sur données réelles ; ADR du choix de méthode ; schémas finaux ; liste d'améliorations | en cours (reste : rejouer la démonstration à partir d'un dossier vide pour vérifier la reproductibilité par un tiers) |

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

Le parseur repère chaque article par son numéro (`L1221-1`, `R1234-2`, `D3141-3`), garde le texte tel qu'écrit dans le PDF, lit la hiérarchie et la date de version quand elles sont lisibles. Le rapport signale les pages sans article, les articles vides et les doublons. Relancer ne crée aucun doublon (clé : numéro + version). La recherche utilise `intfloat/multilingual-e5-base` (téléchargé une fois, environ 1 Go) et ChromaDB (`CHROMA_PATH`).

## Valeurs de référence sourcées et ratio SMIC (M14)

`sql/seed_reference_values.sql` contient les valeurs de référence (SMIC horaire brut, durée maximale de la période d'essai par catégorie), chacune avec sa période de validité (`date_debut`/`date_fin`) et son URL officielle (`source_url`) : `psql "$DATABASE_URL" -f sql/seed_reference_values.sql`. Aucune valeur n'y figure sans source ; la durée de non-concurrence en est volontairement absente (pas de seuil légal national, dépend de la convention collective et du cas d'espèce).

```bash
etics recompute-ratios   # ratio_smic = taux horaire / valeur SMIC en vigueur à date_debut du contrat
```

- La sélection de la valeur applicable à une date (`domain/services/reference_value_selection.py`) est pure et testée unitairement.
- Sans valeur couvrant la date du contrat (ex. contrat postérieur à la dernière période connue), `ratio_smic` est laissé à `NULL` : jamais une valeur devinée.
- `etics reference sample [--n 20] [--seed] [--output] [--force]` tire un échantillon d'articles chargés et écrit une feuille à vérifier à la main (même format que M12, colonne `true_value` à compléter avec le texte tel qu'il figure dans le PDF) ; `etics reference accuracy <csv>` en mesure la conformité.
- `config/detection.yaml` (`trial_period.max_days`, M8) n'est pas rempli automatiquement depuis cette table : l'équipe choisit, parmi les valeurs sourcées, celle qui correspond à la catégorie visée.

## Détection (M8)

Ordre : `etics ingest dataset` → `etics dataset report` → `etics dataset dedupe` → `etics dataset shortcuts` → `etics dataset split` → `etics detect` / `etics train-classifier`.

- **Split** : 80 % train, 10 % dev, 10 % test (`SPLIT_TRAIN_PCT`, `SPLIT_DEV_PCT`, `SPLIT_TEST_PCT`, graine `SPLIT_SEED`), par document, stratifié par dossier, un groupe de quasi-doublons restant dans un seul jeu (voir « Contrôle du jeu de données »). Les ajouts de documents changent le découpage si on le relance : ne le relancer qu'avant d'entraîner ou d'évaluer.
- **Niveau 1, `--method rules`** : règles de `config/detection.yaml`. Aucun seuil légal n'y figure : une valeur `null` désactive la règle (avertissement). Renseigner `max_days` (période d'essai) et `max_months` (non-concurrence) avec leur source pour les activer.
- **Niveau 2, `--method embeddings`** : e5 des clauses, moyenne + maximum, régression logistique par document, étiquette = dossier, `train` seulement, graine fixée. `etics train-classifier` écrit le modèle dans `CLASSIFIER_MODEL_PATH`. Le score du document est reporté sur chacune de ses clauses.
- **Niveau 3, `--method llm_zero|llm_fewshot|llm_rag|llm_rag_fewshot`** : un appel par clause (`--max-clauses` pour plafonner, `--dry-run` pour estimer), modèle `GROQ_MODEL_DETECTION`, cache disque, plafonds `LLM_MAX_CALLS_PER_RUN` / `LLM_TOKEN_BUDGET`. Les exemples viennent de `prompts/fewshot_examples.yaml` (12 synthétiques, à relire par l'équipe) ; si l'un ressemble à une clause `dev`/`test`, la commande refuse de démarrer. Les articles cités doivent figurer parmi ceux fournis (RAG), sinon la clause est rejetée et signalée.
- **Verdict** : niveau maximum des clauses, toxique si ≥ `VERDICT_THRESHOLD_LEVEL` (provisoire, à choisir sur `dev` en M15 ; défaut 50). Aucune mesure de justesse au niveau clause.

## Évaluation et entrepôt (M9)

```bash
etics load-warehouse            # schéma `dwh` : 6 dimensions, 3 faits ; rechargement complet, idempotent
etics evaluate --split dev
etics evaluate --split test --confirm-test   # une seule fois, après avoir figé les réglages sur dev
```

- Le **score d'un document** pour une méthode est le niveau maximum de ses clauses ; un document dont toutes les clauses n'ont pas été évaluées par cette méthode (ex. `--max-clauses`) est exclu et compté dans « documents évalués n/N ».
- Le **seuil** est choisi sur `dev` (rappel maximal sous `EVALUATION_MIN_PRECISION`, défaut 0,7) puis appliqué tel quel à `test` ; sans seuil satisfaisant, seules les AUC sont affichées.
- Métriques (classe positive = dossier `toxique`) : matrice de confusion, précision, rappel, F1, exactitude, ROC-AUC, PR-AUC, ventilées par origine et type de contrat.
- **Garde-fous** : refus si un document ou un groupe est dans deux splits, ou si un split n'a pas les deux classes ; `test` exige `--confirm-test`.
- Les taux de clauses signalées par type de clause sont **descriptifs** : aucune justesse au niveau clause n'est calculée.
- Dans l'entrepôt, `is_toxique_pred` signifie « au moins une clause non saine » (sans seuil) ; les métriques avec seuil viennent de `etics evaluate`.

## Résultats sur données réelles (M15)

Neuf combinaisons méthode/modèle comparées sur `dev` (`data/evaluation/dev/methodes.csv`) ; une seule méthode
confirmée sur `test` (`data/evaluation/test/methodes.csv`), 20/20 documents, 274 appels LLM :

| Méthode (confirmée sur `test`) | Précision | Rappel | F1 | Exactitude | ROC-AUC |
|---|---|---|---|---|---|
| `llm_rag_fewshot/openai/gpt-oss-120b` (seuil 85) | 1,00 [1,00 ; 1,00] | 0,40 [0,10 ; 0,70] | 0,57 [0,22 ; 0,82] | 0,70 | 0,91 [0,75 ; 1,00] |
| Témoin trivial (M13) | — | — | — | 0,59 | — |

Sur `dev`, `llm_fewshot/gpt-oss-120b` obtient un meilleur F1 (0,82 contre 0,75) à couverture complète (20/20) ;
la méthode `llm_rag_fewshot` a quand même été retenue pour la production, au nom de l'**explicabilité** : chaque
verdict de toxicité juridique qu'elle produit cite des articles du Code du travail effectivement vérifiés par le
code, ce que ne permet pas `llm_fewshot` seul. Décision et chiffres complets : [docs/adr/0004-choix-methode-production.md](docs/adr/0004-choix-methode-production.md).
Intervalles de confiance à 95 % par bootstrap ; échantillons de 20 documents par split, donc intervalles larges.

**Rejouer ces résultats sans pipeline ni LLM.** Les 40 documents `dev`+`test` ci-dessus (entièrement fabriqués,
aucun contrat réel), leurs clauses et les verdicts des neuf combinaisons méthode/modèle sont exportés en
instructions `INSERT` dans `sql/dev_test_seed.sql` (généré par `pg_dump --data-only --inserts` sur une copie
filtrée de la base réelle, jamais la base elle-même). Sur une base PostgreSQL vide et dédiée, charger dans l'ordre
`sql/schema_bd.sql`, `sql/schema_dwh.sql` puis `sql/dev_test_seed.sql` (`psql "$UNE_BASE_VIDE" -f
sql/schema_bd.sql && psql "$UNE_BASE_VIDE" -f sql/schema_dwh.sql && psql "$UNE_BASE_VIDE" -f
sql/dev_test_seed.sql`) donne exactement ce tableau et les requêtes d'entrepôt ci-dessus, et permet de relancer
`etics evaluate` ou `make api`/`make ui` sans appeler de LLM. Le référentiel juridique réel (1 006 articles) n'est
pas inclus dans cet export (hors périmètre, se recharge séparément avec de vrais PDF du Code du travail).

## API HTTP (M10, étendue en M16 et M19)

`make api` lance l'API seule sur http://localhost:8001 ; Swagger sur `/docs`, contrat dans `docs/openapi.json` (`make openapi`). `make ui` lance la même API avec le front branché (`frontend/app/`) sur http://localhost:8080, même origine (voir « Front branché », M18).

| Route | Rôle |
|---|---|
| `GET /api/v1/documents?split=&type=&origine=&source=&verdict=&level_min=&level_max=&disagreement_only=&search=&sort=&order=&limit=&offset=` | liste paginée (niveau max, verdict prédit, clauses toxiques) + `stats` globales (M16) |
| `GET /api/v1/documents/export.csv` | export CSV, mêmes filtres que ci-dessus (M16) |
| `GET /api/v1/documents/{id}` | document et champs du contrat (citations dans `contract.details.citations`) |
| `GET /api/v1/documents/{id}/clauses?source=` | clauses et résultats de la source choisie |
| `GET /api/v1/documents/{id}/verdict` | verdict par méthode |
| `POST /api/v1/clauses/{id}/review` | correction humaine facultative (`annotation`, `is_gold`), jamais d'écrasement |
| `GET /api/v1/disagreements?unverified_only=&limit=&offset=` | clauses où les méthodes divergent, non vérifiées d'abord puis par écart décroissant (M16) |
| `GET /api/v1/disagreements/export.csv` | export CSV des désaccords (M16) |
| `GET /api/v1/metrics?split=` | métriques au niveau document avec IC95 %, coût par méthode et listes à relire (`confirm_test=true` pour `test`) |
| `POST /api/v1/chat` | chatbot ancré (document ou droit du travail), sans état serveur, citations vérifiées (M19) |
| `POST /api/v1/documents?filename=&mode=reel\|simulation&analyze=true` | import (corps brut du fichier) puis ingestion et, si accepté, détection immédiate (méthode de production, ADR 0004) |
| `GET /api/v1/health` | base et limites LLM configurées |

Erreurs : `{"error": {"code": "...", "message": "..."}}`. Les résultats portent `source`, `modele`, `prompt_version`. CORS : `CORS_ORIGINS` (vide = désactivé). Guide détaillé : [docs/api.md](docs/api.md).

## Chatbot ancré (M19)

```bash
etics chat ask "Quelle est la durée de la période d'essai ?" --document 5 --dry-run
etics chat ask "Quelle est la durée de la période d'essai ?" --document 5
etics chat ask "Que dit le Code du travail sur le préavis ?"   # sans --document : scope « droit »
```

- Avec `--document ID` : contexte = clauses les plus proches de la question (e5) + champs du contrat (jamais `label_dataset`, qui est une donnée d'évaluation). Sans `--document` : contexte = articles du référentiel juridique — **nécessite d'avoir lancé `etics reference load` au préalable** (M7) ; sans article indexé, `answerable=false` sans appel au LLM.
- Toute citation (`{kind, id}`) est vérifiée contre le contexte réellement fourni ; une citation invalide déclenche une réparation, sinon la réponse devient « je ne peux pas répondre de façon fiable ».
- Sans source pertinente (score sous `CHAT_MIN_RETRIEVAL_SCORE`), aucun appel au LLM. Une réponse acceptée porte toujours la mention fixe « Information, pas un avis juridique. ».
- **Sans état serveur** : l'historique (`CHAT_MAX_HISTORY_TURNS` derniers tours) est renvoyé par l'appelant à chaque appel ; rien n'est stocké côté serveur hors le journal des jetons (`token_usage.jsonl`, sans texte de contrat).
- Modèle : `GROQ_MODEL_CHAT` (défaut `openai/gpt-oss-20b`), sortie structurée (`temperature=0`, sans streaming), mêmes plafonds de sobriété que l'extraction/détection.

## Calibrage de l'extraction (M12)

Un `etics ingest` réel affiche, après la liste des fichiers, un rapport qualité : complétude moyenne, taux de remplissage par champ suivi (`config/quality.yaml`), rejets regroupés par motif, et tout rejet **sans motif** (doit rester vide). Un `--dry-run` n'extrait rien : il ne produit pas ce rapport.

Mesure d'exactitude sur un échantillon vérifié à la main :

```bash
etics extraction sample --n 20            # 10 documents par dossier, graine SPLIT_SEED ; refuse d'écraser sans --force
# ouvrir data/verification/echantillon.csv (séparateur « ; »), comparer au contrat d'origine,
# renseigner la colonne true_value (ABSENT si l'information n'est pas dans le contrat)
etics extraction accuracy data/verification/echantillon.csv
```

Les nombres sont comparés par valeur (35 = 35,0), les textes sans tenir compte de la casse ni des espaces, les dates au format `AAAA-MM-JJ`. Les lignes sans `true_value` sont comptées « non vérifiées » et exclues de l'exactitude. Le CSV contient du texte issu du contrat anonymisé : il reste dans `data/` (ignoré par git). Les mentions obligatoires par type de contrat restent à renseigner par l'équipe dans `config/quality.yaml`.

## Contrôle du jeu de données (M13)

- `etics dataset report` : effectifs par classe, origine et type de contrat. `origine` n'est renseignée nulle part à l'ingestion : tant qu'elle est vide, la ventilation par origine et le contrôle de raccourcis n'en tiennent pas compte (signalé).
- `etics dataset dedupe` : similarité de Jaccard sur des n-grammes de mots du texte nettoyé (`NEAR_DUPLICATE_NGRAM`, défaut 3 ; `NEAR_DUPLICATE_THRESHOLD`, défaut 0,8). **Ces défauts ne sont pas calibrés** : regarder les groupes affichés et ajuster. Les groupes sont les composantes connexes ; `group_id` est recalculé à chaque exécution. Un groupe présent dans les deux dossiers est **bloquant** : la commande sort en erreur et `etics dataset split` refuse de s'exécuter jusqu'à correction du rangement.
- `etics dataset shortcuts` : régression logistique sur longueur, origine et type de contrat seulement, validation croisée groupée. Au-delà de `SHORTCUT_MAX_ACCURACY` (défaut 0,75, à calibrer), alerte : le dossier se devine sans lire le contrat.
- Relecture facultative : `etics review export --n 50` écrit `data/review/relecture.csv` (clauses signalées par une méthode et pas encore relues, texte anonymisé, **sans étiquette de dossier** pour ne pas orienter le relecteur) ; renseigner `review_type` (`saine`, `toxique_moralement`, `toxique_juridiquement`), `review_level` (0–100) et éventuellement `annotator`, puis `etics review import`. Chaque correction est une nouvelle ligne `annotation` (`is_gold`), jamais un écrasement ; les lignes invalides sont listées et la commande sort en erreur. C'est une relecture ponctuelle, pas une vérité terrain complète.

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

## Front branché (M18)

L'équipe dépose l'export Claude Design dans `frontend/design/` (copie brute, jamais modifiée). `frontend/app/` en est la version branchée sur l'API : même apparence, mais les données viennent de `/api/v1` via un unique client (`frontend/app/api.js`, URL de base configurable par `window.ETICS_API_BASE`, même origine par défaut donc sans CORS). Aucune logique métier côté front (pas de seuil, de calcul de salaire ni de verdict) ; HTML/CSS/JS statique, sans étape de build.

`make ui` sert l'API **et** `frontend/app/` sur http://localhost:8080 (`StaticFiles` monté sur `/`, après les routes `/api/v1/*` qui restent prioritaires). Le cahier des charges prévoit le port 8000 ; écart assumé, ce port étant déjà occupé par un autre service sur la machine de développement.

- `Main.dc.html` (`/`) : liste des documents, filtres, statistiques, export CSV.
- `Document.dc.html` : clauses d'un document, filtre par méthode, **correction humaine d'une clause** (`POST /api/v1/clauses/{id}/review`) — chaque correction est une nouvelle ligne `annotation`, jamais un écrasement.
- `Fiche.dc.html` : contrat structuré (salaire normalisé, ratio SMIC, statut de chiffrage).
- `Desaccords.dc.html` : clauses où les méthodes divergent, à relire en priorité.
- `Metriques.dc.html` : métriques au niveau document avec IC95 %.
- `Assistant.dc.html` : panneau de chat branché sur `POST /api/v1/chat`, citations cliquables vers la clause ou l'article, historique tronqué côté front (jamais stocké côté serveur).
- `BaseDonnees.dc.html` : référence statique du schéma (Annexe A.1 du cahier) ; aucun appel API.
- `Import.dc.html` : dépôt d'un contrat, analyse via `POST /api/v1/documents` ; un document accepté est aussitôt détecté par la méthode de production (`llm_rag_fewshot/gpt-oss-120b`, ADR 0004), et la page affiche le verdict, le score et la justification de chaque clause signalée.

Tests : fumée (`GET /` et `GET /api/v1/health`, `tests/unit/interfaces/test_ui_app.py`) et contrat (`tests/unit/interfaces/test_api_contract.py` : tous les chemins utilisés par `api.js` existent dans `docs/openapi.json`).

L'ancien aperçu de l'export brut (`etics.interfaces.api.visual_app`, sans API réelle) n'est plus exposé par `make` ; son code et ses tests restent pour mémoire.

## Démonstration reproductible (M17, en cours)

`make demo` fait tourner tout le pipeline (ingestion → qualité du jeu de données → découpage → entraînement du classifieur → détection (règles, embeddings, LLM zéro-shot, LLM RAG + few-shot) → évaluation → entrepôt → référentiel juridique) sur un petit corpus **synthétique** généré à la volée (12 contrats, 6 clauses toxiques distinctes et leurs 6 équivalents sains — voir `type_clause`, Annexe A.1), puis lance le front sur http://localhost:8081 (port distinct de `make ui`, pour pouvoir tourner même si l'API réelle est déjà lancée sur 8080).

- **Base dédiée** (`<nom configuré>_demo`), créée si besoin, jamais la base réelle. `DATASET_DIR`, `LEGAL_PDF_DIR`, `DATA_DIR`, `CHROMA_PATH` et `CLASSIFIER_MODEL_PATH` sont aussi redirigés vers `demo/` et `data_demo/` : rien dans `data/`, `dataset/` ou `legal/` n'est touché.
- Sans `GROQ_API_KEY`, bascule automatiquement sur `LLM_BACKEND=stub` (zéro clé requise, reproductible par un tiers) ; avec une clé, fait de vrais appels, plafonnés (`LLM_MAX_CALLS_PER_RUN=80`).
- `demo/` et `data_demo/` sont régénérés à chaque exécution (ignorés par git).

**Rejouer les résultats sans pipeline ni LLM.** Le contenu de la base de démo (schéma opérationnel et entrepôt)
est exporté en instructions `INSERT` rejouables dans `sql/demo_seed.sql` (généré par `pg_dump --data-only
--inserts --no-owner --no-privileges` sur la base `_demo`). Sur une base PostgreSQL vide et dédiée (jamais la base
réelle du projet, pour les mêmes raisons que ci-dessus), un clone du dépôt peut charger `sql/schema_bd.sql`,
`sql/schema_dwh.sql` puis `sql/demo_seed.sql`, dans cet ordre (`psql "$UNE_BASE_VIDE" -f sql/schema_bd.sql && psql
"$UNE_BASE_VIDE" -f sql/schema_dwh.sql && psql "$UNE_BASE_VIDE" -f sql/demo_seed.sql`) pour retrouver les mêmes 12
documents, leurs clauses et leurs verdicts de détection, sans exécuter `make demo` ni appeler de LLM.

Limite connue : en mode `stub`, les méthodes LLM (`llm_zero`, `llm_rag_fewshot`) n'écrivent aucune évaluation exploitable (réponse hors schéma attendu) ; seules `regles` et `embeddings_ml` donnent un signal réel dans ce mode — attendu, cohérent avec la mise en garde déjà documentée sur `LLM_BACKEND=stub`.

Fait pour M17 : tableau de résultats et limites sur données réelles (section « Résultats sur données réelles »
ci-dessus), ADR à jour ([docs/adr/](docs/adr/), 4 décisions), schémas finaux ([docs/architecture/](docs/architecture/)),
liste des points d'amélioration futurs ([docs/ameliorations_futures.md](docs/ameliorations_futures.md)), ce README.
Reste à faire pour clôturer M17 : rejouer `make install && make check && make demo` à partir d'un dossier vide,
pour vérifier qu'un tiers peut refaire la démonstration sans aide (critère d'acceptation du cahier des charges).
