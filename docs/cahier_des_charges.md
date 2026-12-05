# Prompt final pour Claude Code — Projet ETICS complet (squelette M0–M11, puis projet M12–M17)

> Copiez tout ce qui suit la ligne de séparation dans Claude Code, comme premier message.
> Après le module M0, Claude Code crée lui-même `CLAUDE.md` (mémoire du projet).

---

## 0. Rôle et boucle de travail (je suis dans la boucle)

Tu es un ingénieur logiciel Python senior. Tu construis le **premier squelette complet** du projet ETICS, **un module à la fois**, en respectant strictement la **Clean Architecture** et le **Clean Code**.

Un « squelette » = structure complète + contrats (interfaces) + implémentation **minimale mais fonctionnelle et testée** de chaque module. Pas de fonctionnalité avancée : on prévoit les points d'extension (`TODO(Mx)` explicites), on ne les implémente pas.

**Je teste moi-même chaque étape.** Protocole, identique pour chaque module :

1. **Plan** : avant d'écrire du code, liste les fichiers que tu vas créer ou modifier et les décisions de conception non évidentes. Si une ambiguïté bloque, pose **3 questions au maximum** ; sinon choisis l'option la plus simple et signale-la.
2. **Réalisation** : un seul module (M0, M1, …), dans l'ordre. Ne touche pas aux modules suivants.
3. **Vérification automatique** : lance `make check` (voir §3) et corrige jusqu'au vert.
4. **Bilan pour mon test manuel** : donne (a) fichiers créés/modifiés, (b) résultat de `make check`, (c) **« Comment tester à la main »** : les commandes **exactes** à copier-coller et le **résultat attendu** (valeurs chiffrées quand l'acceptation en donne), (d) points ouverts.
5. **STOP** : attends mon « go ». Si mon test échoue, je te colle l'erreur : corrige **dans le même module**, relance `make check`, redonne le bilan.
6. **Commit** : un seul commit par module, **uniquement après mon « go »** (Conventional Commits, ex. `feat(domain): add salary normalizer`).

Règles permanentes :
- Aucune dépendance ajoutée sans justification en une phrase.
- **N'invente aucune règle juridique ni aucun seuil légal** : tout seuil vient d'une donnée de référence chargée (M7) ou d'un paramètre ; sinon `TODO`.
- Aucun secret dans le dépôt. **Le jeu de données du projet peut être réel** (vrais contrats) : il vit dans `data/` (ignoré par git, jamais commité, jamais copié dans `tests/`). Les **fixtures de test versionnées restent synthétiques** pour que le dépôt soit partageable.
- **Données réelles : garde-fous permanents** : l'anonymisation (M4) s'applique **avant tout envoi à Groq**, aux journaux et à l'API ; l'identité du salarié n'est jamais stockée (minimisation des données) ; `etics ingest` refuse d'appeler un LLM sur un document dont l'anonymisation n'a pas été exécutée.
- Quand tu hésites : l'option la plus simple, signalée dans le bilan.

## 1. Contexte du projet

ETICS (M2 EID2, Université Sorbonne Paris Nord) : transformer des **contrats de travail non structurés** (PDF, DOCX, TXT) en **données structurées**, puis **détecter les clauses toxiques**.

- Types de toxicité : `saine`, `toxique_moralement` (légale mais injuste ou floue), `toxique_juridiquement` (illicite, disproportionnée ou unilatérale). Niveau : entier 0–100 (tranches 0–30, 31–70, 71–100).
- **Ingestion pilotée par un LLM (Groq)** : le code extrait le texte ; le LLM regroupe des **paragraphes numérotés** en clauses, type chaque clause et remplit les champs du contrat, chaque valeur avec sa **citation exacte** vérifiée par le code. Le texte stocké d'une clause est **reconstruit par le code** à partir des paragraphes d'origine, jamais recopié par le LLM.
- Le **code** calcule (jamais le LLM) : salaire mensuel équivalent temps plein, taux horaire, ratio au SMIC.
- **Détection** (3 niveaux) : (1) règles sur les champs du contrat ; (2) classifieur de **document** : embeddings multilingual-e5 des clauses agrégés (moyenne et maximum) + régression logistique, étiquette = dossier ; (3) LLM + RAG + few-shot, 4 variantes : `llm_zero`, `llm_fewshot`, `llm_rag`, `llm_rag_fewshot`.
- **Chatbot** : assistant de questions-réponses **ancré** sur le contrat ouvert (clauses, champs extraits, détections) et sur le référentiel juridique (RAG), qui répond avec des **sources vérifiées par le code** ou déclare ne pas pouvoir répondre. Modèle : Groq. Voir M19.
- **Vérité terrain : uniquement au niveau du DOCUMENT.** Le jeu de données est rangé en deux dossiers, `toxique/` et `non_toxique/` ; **il n'existe aucune annotation humaine de clause**. L'étiquette du dossier est une étiquette **binaire de document** (`label_dataset`), jamais une étiquette de clause : on ne sait pas quelles clauses sont toxiques, ni si elles le sont moralement ou juridiquement. Elle est probablement **bruitée** (un contrat du dossier `non_toxique` peut contenir une clause discutable).
- **Évaluation** : au niveau du **document** (matrice de confusion, précision, rappel, F1 de la classe `toxique`, ROC-AUC et PR-AUC sur le score du document), rappel prioritaire, séparation train/dev/test **par document, stratifiée par étiquette, groupée par quasi-doublons**, résultats ventilés par origine (réel / modèle / généré). **Aucune métrique de justesse au niveau de la clause** : seulement des statistiques descriptives et une relecture manuelle ciblée.
- **Interface** : **tu ne construis aucune interface graphique**. Elle est conçue à part par l'équipe avec Claude Design. Toi, tu fournis une **API HTTP (FastAPI) documentée** (OpenAPI) qui expose tout ce dont elle a besoin (annexe C), sans logique métier dans l'API. **Entrepôt** en étoile (3 faits, 6 dimensions) alimenté par SQL.

Modèle de données : **annexe A**. Configuration : **annexe B**.

## 2. Sobriété d'usage du LLM (contrainte forte : quotas limités)

- **Un appel par document (ou par morceau)**, jamais un appel par clause pour l'ingestion.
- **`--dry-run`** obligatoire sur toute commande qui appelle un LLM : affiche modèle, nombre d'appels et estimation de jetons, **sans appeler**.
- **Cache** des réponses LLM (clé : hash de modèle + version du prompt + messages + schéma) ; un résultat existant n'est **jamais** recalculé.
- **Plafonds configurables** `LLM_MAX_CALLS_PER_RUN` et `LLM_TOKEN_BUDGET` : arrêt propre et rapport quand ils sont atteints.
- La détection par LLM ne s'exécute que sur le split demandé (`--split dev|test`), **jamais sur tout le corpus par défaut**.
- Les **tests automatiques n'appellent jamais** un vrai LLM (fakes) ; les tests réels sont marqués `integration`.
- Tout ce qui peut se faire par le code (hash, extraction, calculs, règles, contrôles) se fait **sans LLM**.

## 3. Environnement Python dédié

- Python ≥ 3.11. **Environnement virtuel dédié** `.venv` à la racine ; **aucune installation globale**.
- Gestionnaire : `uv` s'il est disponible (`uv venv`, `uv sync`), sinon `python -m venv .venv` + `pip`. Dis-moi lequel tu utilises.
- `pyproject.toml` (PEP 621), disposition `src/`, versions épinglées (fichier de verrouillage commité). Groupes de dépendances : `core`, `dev`, `extraction` (pdfplumber, python-docx, pytesseract), `llm` (groq), `vector` (chromadb, sentence-transformers), `ml` (scikit-learn), `api` (fastapi, uvicorn).
- Configuration par variables d'environnement (`pydantic-settings`) ; `.env.example` commité, `.env` ignoré par git.
- `Makefile` : `install`, `check`, `test`, `lint`, `format`, `db-init`, `api` (serveur local), `openapi` (exporte `docs/openapi.json`), `ui` (API + front servis ensemble, voir M18).
- **`make check`** = `ruff check` + `ruff format --check` + `mypy --strict` + `lint-imports` + `pytest -m "not integration"`.
- Les tests `integration` (PostgreSQL, Groq réel, ChromaDB) ne tournent que si les variables d'environnement correspondantes sont présentes ; ignorés sinon.

## 4. Architecture : Clean Architecture

Quatre couches. **Règle de dépendance : les imports pointent toujours vers l'intérieur.**

| Couche | Rôle | Peut importer | Ne doit jamais importer |
|---|---|---|---|
| `domain` | entités, objets-valeurs, services métier purs, erreurs | bibliothèque standard uniquement | tout le reste (pas de pydantic, SQLAlchemy, groq…) |
| `application` | cas d'usage, **ports** (`typing.Protocol`), DTO et schémas de sortie | `domain` (+ `pydantic` pour les DTO, sans entrée-sortie) | `infrastructure`, `interfaces` |
| `infrastructure` | adaptateurs qui implémentent les ports (PostgreSQL, fichiers, Groq, Chroma, scikit-learn) | `application`, `domain` | `interfaces` |
| `interfaces` | CLI (Typer), API FastAPI | `application`, `domain` | `infrastructure` (sauf via `container.py`) |

- **Composition root** `container.py` : seul endroit où l'on instancie des adaptateurs concrets, injectés **par constructeur**.
- **Règle imposée par `import-linter`** (contrats dans `pyproject.toml`) : `domain` ← `application` ← `infrastructure` / `interfaces` ; `domain` sans dépendance externe. `lint-imports` fait partie de `make check`.
- **Nommage** : identifiants du code en **anglais** ; textes utilisateur et prompts en **français** ; **tables SQL en français** (annexe A). La traduction se fait **uniquement** dans `infrastructure/persistence`.

## 5. Règles de Clean Code

- Une fonction, une responsabilité ; fonctions courtes (idéalement < 20 lignes) ; au plus 3 paramètres positionnels (sinon objet-valeur ou arguments nommés).
- Noms explicites et prononçables ; pas d'abréviation obscure ; commentaires pour le « pourquoi », jamais pour répéter le code.
- **Typage complet** (`mypy --strict`) ; objets-valeurs **immuables** (`@dataclass(frozen=True)`) ; pas de variable globale ni d'état partagé caché.
- **Erreurs métier = exceptions du domaine** (hiérarchie sous `EticsError`) ; aucune exception avalée ; **pas de `print`** (module `logging`).
- Pas de duplication (extraire dès la 2ᵉ répétition) ; pas de code mort ; pas de « God class » ni de module `utils` fourre-tout.
- **Tests** : chaque service du domaine a des tests unitaires ; chaque cas d'usage est testé avec des **faux adaptateurs** (`tests/fakes/` : `FakeLLMClient`, `InMemory…Repository`…). Style Arrange-Act-Assert, un comportement par test.
- Docstrings courtes (français) sur les classes et fonctions publiques.

## 6. Ce que le code DOIT faire et NE DOIT PAS faire

**Il doit :**
- séparer strictement les couches et injecter toutes les dépendances par constructeur ;
- être **idempotent** (clé : `sha256` pour les documents ; clé de cache pour le LLM) ;
- garantir la **traçabilité** : citation exacte, `model_id`, `prompt_version`, date, dans chaque résultat produit par un LLM ;
- exprimer l'absence d'information par `None` + un statut explicite (`ChiffrageStatus`), jamais par une valeur devinée ;
- produire des résultats **reproductibles** (`temperature=0`, graines fixées pour le ML) ;
- journaliser (`logging`) et renvoyer des messages d'erreur exploitables ;
- rejeter avec un **motif** (table `controle_qualite`) plutôt que charger une donnée douteuse.

**Il ne doit pas :**
- appeler un LLM, un réseau ou une base depuis `domain` ;
- coder en dur un seuil légal, le SMIC, une clé ou une URL ;
- laisser un LLM écrire le texte stocké d'une clause, faire un calcul, ou décider d'un statut de chiffrage ;
- convertir un net en brut, ni déduire une périodicité absente ;
- envoyer à un LLM, journaliser, exposer par l'API ou commiter des données personnelles non anonymisées, même si le jeu de données est réel ;
- traiter l'étiquette du dossier comme une étiquette de clause, ni entraîner ou régler quoi que ce soit au niveau clause sur cette étiquette ;
- utiliser comme exemple few-shot une clause d'un document des splits `dev` ou `test` (ou un quasi-doublon d'un tel document) ;
- laisser un document ou un quasi-doublon se retrouver dans deux splits ;
- mettre de la logique métier dans l'interface, la CLI ou le SQL ;
- ajouter une fonctionnalité d'un module suivant, ni une dépendance non justifiée ;
- commiter `.env`, `data/` ou un contrat réel, ni copier un contrat réel dans `tests/`.

## 7. Arborescence cible

```
etics/
├── CLAUDE.md  Makefile  pyproject.toml  .env.example  .gitignore
├── sql/        schema_bd.sql · schema_dwh.sql · etl_dwh.sql · seed_reference_values.sql
├── prompts/    prompts versionnés (extraction, détection) · fewshot_examples.yaml
├── frontend/   interface conçue avec Claude Design (design/ = export brut, app/ = version branchée sur l'API) ; hors src/etics
├── data/       ignoré par git (raw/, processed/, chroma/, llm_cache/)
├── src/etics/
│   ├── domain/          entities.py · value_objects.py · errors.py · services/ (salary, document_verdict, contract_rules)
│   ├── application/     ports/ (llm_client, text_extractor, anonymizer, vector_store, embedder,
│   │                    repositories, toxicity_detector, clock) · use_cases/ (ingest_document,
│   │                    extract_contract, compute_quality, detect_toxicity, evaluate_methods, ask_question,
│   │                    load_warehouse, review_clause) · dto.py
│   ├── infrastructure/  config.py · persistence/ · extraction/ · legal/ (article_parser) · llm/ (groq_client, cache) ·
│   │                    vector/ (chroma_store, e5_embedder) · detection/
│   ├── interfaces/      cli/main.py (Typer) · api/ (app.py, routes/, schemas.py)
│   └── container.py
└── tests/  unit/ · integration/ · fakes/ · fixtures/ (contrats synthétiques ou anonymisés)
```

## 8. Modules à réaliser (un par un)

Pour chaque module : périmètre, ce qu'il **ne doit pas** faire, **comment je teste**, critère d'acceptation. Arrête-toi après chacun.

**M0 — Socle du dépôt.**
Périmètre : `.venv`, `pyproject.toml`, `Makefile`, ruff, mypy strict, pytest, import-linter (contrat des couches), pre-commit, `.gitignore`, `.env.example`, logging, arborescence vide avec `__init__.py`, **création de `CLAUDE.md`** (architecture, règle de dépendance, conventions, commandes, ordre des modules).
Ne doit pas : contenir de code métier.
Je teste : `make install` puis `make check` (vert) ; j'ajoute dans `domain` un `import etics.infrastructure` → `lint-imports` doit échouer.
Acceptation : `make check` vert sur le dépôt vide ; la violation volontaire est détectée.

**M1 — Domaine.**
Périmètre : objets-valeurs (`ToxicityLevel` 0–100 avec tranche, `ToxicityType`, `ContractType`, `Origin`, `Split`, `ChiffrageStatus`, `Money`, `Periodicity`), entités, erreurs, services :
- `SalaryNormalizer` : mensuel équivalent temps plein = montant × 35 ÷ durée hebdomadaire ; taux horaire = mensuel ÷ (durée hebdomadaire × 52 ÷ 12) ; annuel→mensuel (÷ nombre de mois) ; horaire→mensuel (× 35 × 52 ÷ 12) ; hebdomadaire→mensuel (× 52 ÷ 12). Statuts : `FIXED`, `RANGE`, `REFERS_TO_AGREEMENT`, `UNSPECIFIED`, `NOT_CONVERTIBLE` (forfait en jours, net sans taux, montant sans périodicité).
- `SmicRatio` : taux horaire ÷ valeur de référence **passée en paramètre**.
- `DocumentVerdictPolicy` : stratégie interchangeable (défaut : niveau maximum des clauses).
- `contract_rules` : interface de règle + 1 règle d'exemple (période d'essai > maximum **passé en paramètre**).
Ne doit pas : importer quoi que ce soit hors bibliothèque standard ; contenir une valeur légale en dur ; convertir net↔brut.
Je teste : `pytest tests/unit/domain -q` ; commande d'une ligne fournie par toi pour : **1 400 € brut/mois à 28 h → équivalent temps plein 1 750 €, taux horaire ≈ 11,54 €** ; **2 000 € brut/mois à 35 h → taux horaire ≈ 13,19 €**.
Acceptation : tous les cas du normaliseur testés ; `domain` sans dépendance externe.

**M2 — Ports et cas d'usage (contrats).**
Périmètre : tous les ports en `typing.Protocol` (`LLMClient.generate_structured(messages, schema) -> dict`, etc.), DTO, signatures des cas d'usage, `tests/fakes/`, premiers tests.
Ne doit pas : contenir d'implémentation concrète (réseau, base, fichiers).
Je teste : `pytest tests/unit/application -q`.
Acceptation : `IngestDocument` de bout en bout **avec uniquement des fakes** passe au vert.

**M3 — Persistance PostgreSQL.**
Périmètre : `sql/schema_bd.sql` (annexe A), dépôts SQLAlchemy Core ou psycopg, mappage tables françaises ↔ entités anglaises, insertion idempotente (`sha256`), transactions, `make db-init`.
Ne doit pas : exposer de SQL ou de type SQLAlchemy hors `infrastructure/persistence`.
Je teste : `make db-init` sur ma base, puis `pytest -m integration` (si `DATABASE_URL`) : insertion, relecture, relance sans doublon.
Acceptation : tests d'intégration verts ; 6 tables + vue créées.

**M4 — Extraction de fichiers (déterministe).**
Périmètre : SHA-256 ; PDF (pdfplumber) et DOCX ; OCR **optionnel** derrière `OCR_ENABLED` (Tesseract fra+eng) ; nettoyage (en-têtes/pieds répétés, mots coupés) ; anonymiseur à expressions régulières (e-mails, téléphones, IBAN, numéros de sécurité sociale, balises pour noms propres signalés) ; découpe en **paragraphes numérotés** (`P1`, `P2`, …) ; commande **`etics inspect <fichier>`** (affiche les paragraphes numérotés).
Ne doit pas : appeler un LLM ; modifier le texte au-delà du nettoyage documenté.
Je teste : `etics inspect tests/fixtures/<contrat>.pdf`.
Acceptation : le texte reconstruit à partir des paragraphes est **identique** au texte nettoyé.

**M5 — Adaptateur Groq et extraction pilotée par le LLM.**
Périmètre :
- `GroqLLMClient` : sortie structurée `json_schema`, `temperature=0`, modèle configurable (défaut `openai/gpt-oss-20b`), **reprise sur 429** (lire `retry-after`, sinon attente exponentielle, essais plafonnés), **journal des jetons**, limiteur de débit côté client, **cache disque** des réponses, plafonds `LLM_MAX_CALLS_PER_RUN` / `LLM_TOKEN_BUDGET`.
- Schéma d'extraction (Pydantic, dans `application/dto`) : clauses = listes d'ids de paragraphes + type ; champs du contrat avec **citation exacte** pour chaque valeur.
- Cas d'usage `ExtractContract` : prompt versionné (`prompts/`), appel, **validation** (schéma, citation retrouvée dans la clause, plausibilité), **une** réparation sinon rejet motivé, reconstruction du texte des clauses par le code, champs normalisés via `SalaryNormalizer`, documents longs par morceaux avec recouvrement puis fusion, `model_id` + `prompt_version` + date dans `details`.
- Commande `etics extract <fichier> [--dry-run]`.
Ne doit pas : appeler Groq dans un test automatique ; mettre une clé dans le code ; laisser le LLM écrire le texte des clauses ni calculer le salaire.
Je teste : `etics extract <fichier> --dry-run` (appels et jetons estimés, sans appel) ; puis, avec ma `GROQ_API_KEY`, `etics extract <fichier>` sur **un** contrat synthétique : JSON affiché ; relance → réponse **servie par le cache** (aucun nouvel appel).
Acceptation : tests avec `FakeLLMClient` (JSON valide ; invalide puis réparé ; citation introuvable) ; un test `integration` Groq.

**M6 — Contrôles qualité et chargement.**
Périmètre : `ComputeQuality` (champs manquants, valeurs hors plage, mentions obligatoires **configurables** par type de contrat, citations introuvables, `completude_pct`) ; `IngestDocument` complet (inventaire → extraction → anonymisation → LLM → validation → qualité → chargement transactionnel) ; `etics ingest <dossier> [--dry-run]` avec rapport (acceptés, rejetés + motifs) ; **l'étiquette `label_dataset` est déduite du nom du dossier parent** (`toxique` ou `non_toxique`, noms configurables via `LABEL_FOLDERS`) et stockée avec `label_source = dossier` ; dossier inconnu → `NULL` et avertissement ; un même `sha256` trouvé dans les deux dossiers → rejet bloquant avec motif.
Ne doit pas : charger un document rejeté ; coder en dur la liste des mentions obligatoires.
Je teste : `etics ingest tests/fixtures --dry-run`, puis réel avec `FakeLLMClient` (option de config), puis requête SQL de contrôle (comptes par table) ; relance → aucun doublon.
Acceptation : 3 contrats synthétiques de bout en bout ; relance idempotente.

**M7 — Référentiel juridique et recherche vectorielle.**
Périmètre : chargement du Code du travail depuis des **PDF locaux** (dossier `LEGAL_PDF_DIR`, défaut `data/legal`) dans `reference_juridique`, en **réutilisant l'extracteur PDF de M4** (aucun LLM) ; `LegalArticleParser` (infrastructure) : repère chaque article par son numéro (ex. `L1221-1`, `R1234-2`, `D3141-3`) avec une expression régulière, garde le texte exact, la hiérarchie (partie, livre, titre, chapitre) quand elle est lisible, et la **date de version** lue sur le document ou, à défaut, fournie par paramètre ; ré-exécution **idempotente** (clé : numéro d'article + version) ; rapport d'analyse (nombre d'articles trouvés, pages sans article, articles au texte vide ou doublonnés) ; `ChromaStore` + `E5Embedder` (préfixes `"passage: "` et `"query: "`) ; `seed_reference_values.sql` : SMIC horaire brut **avec période de validité et URL de source** (valeurs à renseigner par l'équipe, **ne rien inventer**) ; `etics reference load` et `etics reference search "<texte>"`.
Ne doit pas : télécharger quoi que ce soit sans que je le demande ; contenir de valeur légale non sourcée ; réécrire, résumer ou « corriger » un article (le texte stocké est celui du PDF) ; ignorer silencieusement une page non analysable (elle figure dans le rapport).
Je teste : `etics reference load`, puis `etics reference search "période d'essai"`.
Acceptation : sur un **PDF synthétique de 5 articles** en fixture, le parseur en trouve exactement 5 avec les bons numéros ; la recherche renvoie les articles attendus sur un mini-jeu de test ; relance sans doublon.

**M8 — Détection (niveaux 1 à 3).**
Périmètre : deux ports : `ToxicityDetector` (clause → type, niveau, justification) et `DocumentClassifier` (document → score, verdict). **Aucune détection n'est entraînée sur des étiquettes de clause** (il n'y en a pas).
- Niveau 1 : `RulesDetector` (clause et champs du contrat ; seuils passés en paramètre, jamais en dur).
- Niveau 2 : `EmbeddingsDocumentClassifier` : e5 des clauses, agrégés en moyenne et maximum, régression logistique **au niveau du document**, étiquette = dossier ; entraîné sur `train` uniquement ; validation croisée stratifiée par document et par groupe de quasi-doublons si le corpus est petit ; graine fixée ; expose un score. `etics train-classifier`.
- Niveau 3 : `LlmRagFewshotDetector`, options `use_rag` / `use_fewshot` (4 variantes) ; **exemples few-shot issus de `prompts/fewshot_examples.yaml`**, bibliothèque de 12 exemples au plus rédigée par l'équipe (synthétiques), classes équilibrées, **jamais tirés d'un document dev/test** ; sélection dynamique par similarité dans cette bibliothèque ; articles cités vérifiés (rejet si absents des articles fournis) ; modèle par défaut `openai/gpt-oss-120b` ; **cache** (clé : clause + source + modèle + version du prompt).
- `etics detect --method … --split … [--dry-run]`. Le verdict de document vient de `DocumentVerdictPolicy` appliquée aux clauses (seuil = paramètre, choisi sur `dev` en M15).
Ne doit pas : utiliser le dossier comme étiquette de clause ; régler un seuil ou un hyperparamètre sur `test` ; traiter tout le corpus par défaut ; recalculer un résultat en cache.
Je teste : `etics detect --method rules --split dev`, `etics train-classifier`, puis `--method llm_rag_fewshot --split dev --dry-run`, puis réel sur **3 clauses**.
Acceptation : tests avec fakes ; test d'absence de fuite (aucun exemple few-shot issu d'un document dev/test ni d'un quasi-doublon) ; le classifieur est entraîné sans aucun document de `dev`/`test`.

**M9 — Évaluation (niveau document) et entrepôt.**
Périmètre : `sql/schema_dwh.sql`, `sql/etl_dwh.sql` ; `EvaluateMethods` **au niveau document** : matrice de confusion, précision, rappel, F1 de la classe `toxique`, exactitude, ROC-AUC et PR-AUC sur le score du document ; résultats ventilés par `origine` et par type de contrat ; **seuil du verdict choisi sur `dev`** (maximiser le rappel sous une précision minimale configurable), puis **figé** pour `test` ; **garde-fous** : refus d'un jeu où un document ou un quasi-doublon est dans deux splits, ou si une classe est absente d'un split ; **statistiques descriptives au niveau clause sans mesure de justesse** (taux de clauses signalées dans les documents toxiques et non toxiques, par type de clause) ; `etics load-warehouse` et `etics evaluate`.
Ne doit pas : présenter une mesure de justesse au niveau clause ; calculer les métriques ailleurs que dans le cas d'usage ; masquer un document fuyant.
Je teste : `etics load-warehouse` puis `etics evaluate --split dev` ; vérification d'un petit cas calculé à la main.
Acceptation : tests unitaires des métriques sur une petite matrice de confusion calculée à la main ; test du garde-fou de fuite.

**M10 — API HTTP pour l'interface (FastAPI).**
Périmètre : API **mince** au-dessus des cas d'usage (annexe C) : documents, contrat structuré, clauses avec toxicité, verdict, correction humaine **optionnelle** (`ReviewClause`, écrit dans `toxicite` avec `source = annotation`), métriques, import de fichier. Schémas de réponse Pydantic **stables et versionnés** (`/api/v1`), CORS configurable, format d'erreur uniforme, `make api`, `make openapi`.
Ne doit pas : contenir de logique métier ni de SQL ; construire une interface (HTML, Streamlit…) ; exposer un texte non anonymisé ; casser un schéma publié sans changer de version.
Je teste : `make api`, puis `curl` sur `/api/v1/documents` et `/api/v1/documents/{id}/clauses`, et `/docs` (Swagger) dans le navigateur ; j'envoie une correction et je vérifie la ligne en base.
Acceptation : tests avec `TestClient` et dépôts en mémoire ; `ReviewClause` testé hors HTTP ; `docs/openapi.json` généré.

**M11 — Documentation.**
Périmètre : `README.md` (installation, configuration, commandes, ordre d'exécution) ; `docs/api.md` (guide de l'API pour le front conçu avec Claude Design) ; diagrammes d'architecture fournis par l'équipe ; 3 courtes ADR (`docs/adr/`) : Clean Architecture, ingestion pilotée par le LLM avec garde-fous, fusion des tables de toxicité.
Je teste : à partir d'un dossier vide, `make install && make check` puis `etics ingest` sur les fixtures.
Acceptation : un nouvel arrivant y parvient sans aide.

## 9. Définition de « terminé » pour chaque module

- `make check` vert ; tests unitaires pour toute logique métier ; fakes pour les ports ;
- aucun import qui viole la règle de dépendance ;
- `CLAUDE.md` mis à jour si une convention a changé ;
- bilan avec « Comment tester à la main » donné, puis **attente de mon « go »** ; commit **après** mon « go ».

## 10. Phase 2 : du squelette au projet complet (M12 à M17)

**Phase 1 = M0 à M11** (squelette). Fin de phase 1 : un contrat synthétique traverse toute la chaîne (ingestion → détection → évaluation → entrepôt → API). Je l'écris : « phase 1 validée ».
**Phase 2 = M12 à M17**, uniquement après cette validation, avec la même boucle (plan → réalisation → `make check` → bilan → STOP → « go » → commit). Les règles des §2 à §6 restent identiques ; aucun module n'élargit le périmètre sans mon accord.

**M12 — Calibrage de l'extraction sur contrats réels.**
Périmètre : traiter nos **contrats réels** (dans `data/`, jamais commités, anonymisés avant tout envoi au LLM) ; mesurer, champ par champ, le taux de remplissage et d'exactitude contre une vérification manuelle d'un échantillon ; ajuster le prompt (nouvelle `prompt_version`), la liste des champs et les mentions obligatoires par type de contrat (CDI, CDD, temps partiel, stage, alternance) ; gérer les documents longs (ex. 64 pages) par morceaux.
Ne doit pas : modifier le domaine pour « faire passer » un cas ; inventer une règle légale.
Je teste : `etics ingest data/raw --dry-run` puis réel ; rapport de qualité (complétude moyenne, rejets et motifs).
Acceptation : rapport d'exactitude par champ sur l'échantillon vérifié ; aucun rejet sans motif.

**M13 — Étiquettes de dossier, quasi-doublons et découpage.**
Périmètre : contrôle des étiquettes issues des dossiers (rapport d'équilibre : nombre de documents par classe, par origine, par type de contrat) ; **détection des quasi-doublons** (similarité de documents, seuil configurable, jamais en dur) et attribution d'un `group_id` ; alerte bloquante si un document ou un groupe apparaît dans les deux dossiers ; **découpe train/dev/test stratifiée par étiquette et groupée par `group_id`**, graine fixée ; **contrôle de raccourcis** : classifieur de référence très simple (longueur, origine, type de contrat) pour détecter une fuite de style entre dossiers (par exemple si les contrats « générés » sont tous dans un seul dossier) ; **relecture manuelle facultative** : `etics review export --n 50` exporte un échantillon de clauses signalées pour une vérification humaine ponctuelle, `etics review import` réimporte les corrections (`source = annotation`, `is_gold = true`) ; sans relecture, rien n'est requis.
Ne doit pas : écraser une correction sans trace ; mettre un document ou un groupe dans deux splits ; présenter la relecture comme une vérité terrain complète.
Je teste : `etics dataset report`, `etics dataset split --seed 42`, `etics review export --n 50`.
Acceptation : test du split groupé et stratifié sur un petit jeu ; test de détection d'un quasi-doublon placé dans l'autre dossier.

**M14 — Référentiel juridique complet et SMIC sourcé.**
Périmètre : chargement complet des articles du Code du travail utiles depuis les **PDF** fournis par l'équipe (parseur de M7, contrôle du rapport d'analyse : articles manquants ou tronqués, vérification manuelle d'un échantillon de 20 articles) ; table des valeurs de référence (SMIC, durées maximales) **chacune avec période de validité et URL officielle** ; recalcul de `ratio_smic` selon la date du contrat.
Ne doit pas : contenir une valeur sans source ; télécharger sans ma demande.
Je teste : `etics reference load`, `etics reference search "<requête>"`, `etics recompute-ratios`.
Acceptation : toute valeur de la table a une source ; test unitaire de la sélection de la valeur par date.

**M15 — Évaluation complète des méthodes (niveau document).**
Périmètre : exécution des 3 niveaux et des 4 variantes LLM sur `dev` puis, **une seule fois**, sur `test` ; tableau comparatif au niveau document (précision, rappel, F1, ROC-AUC, PR-AUC) avec **intervalle de confiance par rééchantillonnage de documents** (le corpus est petit) ; comparaison à la **référence triviale** de M13 ; ventilation par origine ; **liste des faux négatifs** (documents `toxique` sans clause signalée) et **des clauses signalées dans les documents `non_toxique`**, pour **relecture manuelle** par l'équipe (certains documents peuvent être mal rangés) ; coût (appels, jetons) par méthode ; export CSV et figures.
Ne doit pas : lancer le LLM sur tout le corpus ; régler un seuil ou un hyperparamètre sur `test` ; dépasser les plafonds sans me prévenir ; conclure sur la justesse du type de toxicité (moral / juridique), qu'aucune étiquette ne permet de mesurer.
Je teste : `etics evaluate --split dev --dry-run`, puis réel, puis `--split test` sur mon « go » explicite.
Acceptation : tableau reproductible (relance = mêmes chiffres grâce au cache et aux graines).

**M16 — API complète pour l'interface Claude Design.**
Périmètre : ce que l'interface conçue par l'équipe réclame, **sans casser `/api/v1`** : filtres (type de contrat, méthode, niveau, split), statistiques (répartition par type de contrat et de clause, comparaison des méthodes), contrat structuré (salaire normalisé, ratio SMIC et statut), liste des désaccords entre méthodes pour la file de relecture, export CSV, pagination et tri ; mise à jour de `docs/openapi.json` et `docs/api.md`. Je te donnerai les besoins constatés en testant le front.
Ne doit pas : construire une interface ; contenir de logique métier ou de SQL ; supprimer ou renommer un champ publié.
Je teste : appels `curl` / Swagger, puis parcours complet depuis le front sur un document réel anonymisé.
Acceptation : chaque endpoint est testé avec `TestClient` ; toute écriture passe par un cas d'usage testé hors HTTP.

**M19 — Chatbot ancré (cas d'usage + endpoint), à réaliser avant M18.**
Périmètre : cas d'usage `AskQuestion` (couche `application`, ports existants : `LLMClient`, `VectorStore`, `Embedder`, dépôts) et endpoint `POST /api/v1/chat`. Deux portées : (a) **document** (`document_id` fourni) : contexte = clauses les plus proches de la question (e5), champs du contrat, détections de toxicité avec justification ; (b) **droit** (sans document) : contexte = articles du référentiel (M7). Pas de génération de requêtes SQL, pas de statistiques sur le corpus.
- Appel Groq en **sortie structurée** `{answerable: bool, answer: str, citations: [{kind: clause|article|field, id}]}` (donc sans streaming), `temperature=0`, modèle `GROQ_MODEL_CHAT` (défaut `openai/gpt-oss-20b`).
- **Vérification par le code** : toute citation doit désigner un élément **effectivement fourni** dans le contexte ; sinon une réparation, puis réponse « je ne peux pas répondre de façon fiable ». Sans source pertinente, `answerable = false` sans appel au modèle de génération si le score de recherche est sous un seuil **configurable**.
- **Sans état serveur** : le front renvoie les derniers tours (`CHAT_MAX_HISTORY_TURNS`) ; aucune conversation n'est stockée ; seul le journal des jetons est écrit.
- Sobriété : cache, plafonds `LLM_MAX_CALLS_PER_RUN` / `LLM_TOKEN_BUDGET`, au plus `CHAT_MAX_CONTEXT_CHUNKS` extraits dans le prompt, `--dry-run` sur la commande `etics chat ask "<question>" [--document ID] [--dry-run]`.
Ne doit pas : répondre hors du contexte fourni ; inventer un article, un seuil légal ou une valeur de SMIC ; présenter une réponse comme un **avis juridique** (mention fixe dans la réponse) ; mêler le contenu de deux documents ; recevoir ou renvoyer un texte non anonymisé ; **donner au modèle l'étiquette du dossier** (`label_dataset`), qui est une donnée d'évaluation et non une information du contrat ; dépendre d'un appel LLM dans un test automatique.
Je teste : `etics chat ask "Quelle est la durée de la période d'essai ?" --document <id> --dry-run`, puis réel ; `etics chat ask "Que dit le Code du travail sur …" ` ; une question hors sujet doit être refusée ; puis `curl` sur `/api/v1/chat`.
Acceptation : tests avec `FakeLLMClient` : (1) réponse citant des éléments du contexte, acceptée ; (2) citation d'un élément absent du contexte, rejetée puis réparée ou refusée ; (3) question hors sujet ou sans source, `answerable = false` ; (4) aucune fuite d'un autre document ; (5) `label_dataset` absent du prompt.

**M18 — Intégration du front conçu avec Claude Design (à réaliser avant M17, quand le front est prêt).**
Périmètre : l'équipe dépose l'export du front dans `frontend/design/` (**copie brute, jamais modifiée**) ; tu produis `frontend/app/`, la version branchée sur l'API :
- le **panneau de chat** branché sur `POST /api/v1/chat` (historique tronqué côté front, citations cliquables vers la clause ou l'article) ;
- **un seul client d'API** (`frontend/app/api.*`), typé d'après `docs/openapi.json`, URL de base configurable ; remplacement des données d'exemple par les appels réels, **sans changer l'apparence** ;
- **aucune logique métier** côté front : pas de seuil, de calcul de salaire ni de verdict ;
- **simple par défaut** : HTML/CSS/JS statique sans étape de build ; un outil de build (Vite, etc.) **seulement si l'export l'impose**, avec justification en une phrase ;
- **servi par FastAPI** (`StaticFiles` monté sur `/`, même origine que l'API, donc sans CORS) : `make ui` lance l'ensemble sur `http://localhost:8000` ; si un outil de build existe, `make ui-build` précède `make ui` ;
- le front reste **hors `src/etics`** : il ne fait partie d'aucune couche Python et ne parle qu'à l'API ; `import-linter` ne le concerne pas.
Ne doit pas : modifier l'API pour les besoins du front hors M16 (un champ manquant est listé, pas contourné) ; dupliquer de logique métier ; embarquer des données réelles, `node_modules` ou fichiers générés dans le dépôt ; toucher `frontend/design/`.
Je teste : `make ui`, puis parcours complet dans le navigateur : liste → document → correction d'une clause → vérification de la ligne en base.
Acceptation : test de fumée (`GET /` renvoie la page, `GET /api/v1/health` répond) ; **test de contrat** : tous les chemins et champs utilisés par `api.*` existent dans `docs/openapi.json` ; parcours manuel validé.

**M17 — Livrables finaux.**
Périmètre : `README` final, ADR à jour, schémas finaux (architecture, base, entrepôt, flux), tableau de résultats et limites, script de démonstration reproductible (`make demo`) sur données synthétiques ; liste des points d'amélioration futurs.
Je teste : à partir d'un dossier vide, `make install && make check && make demo`, puis le front Claude Design branché sur l'API.
Acceptation : un tiers refait la démonstration sans aide.

**Commence maintenant par M0** : annonce d'abord ta liste de fichiers et tes choix (gestionnaire d'environnement, versions), puis réalise le module.

---

## Annexe A — Modèle de données

### A.1 Base PostgreSQL (6 tables + 1 vue) — noms français, entités anglaises

| Table SQL | Entité du domaine | Attributs |
|---|---|---|
| `document` | `Document` | document_id (PK), filename, source_url, origine (reel / modele / genere), label_dataset (toxique / non_toxique / NULL), label_source (dossier), group_id (groupe de quasi-doublons), contract_type (CDI, CDD, stage, alternance, temps_partiel), file_format, sha256 (UNIQUE), nb_pages, ocr_used, text_clean, split (train / dev / test), collected_at |
| `clause` | `Clause` | clause_id (PK), document_id (FK), position, title, text, theme, type_clause (non_concurrence, mobilite, exclusivite, confidentialite, dedit_formation, propriete_intellectuelle, astreinte, teletravail, forfait, objectifs, remuneration_variable, non_debauchage, delegation_pouvoirs), page, details (JSON) |
| `contrat` | `Contract` | contrat_id (PK), document_id (FK, UNIQUE), employeur_nom, employeur_secteur, employeur_taille, employeur_region, intitule_poste, statut, lieu_travail, mobilite, date_debut, date_fin, motif_cdd, convention_collective, essai_duree_jours, preavis_jours, duree_hebdo_h, forfait_jours, teletravail, jours_conges, signe_complet, brut_ou_net, salaire_base_brut_mensuel_tp, taux_horaire_brut, part_variable_pct, ratio_smic, statut_chiffrage (chiffre_fixe, fourchette, renvoi_convention, non_precise, non_convertible), completude_pct, details (JSON) |
| `toxicite` | `ToxicityAssessment` | toxicite_id (PK), clause_id (FK), source (annotation, regles, embeddings_ml, llm_zero, llm_fewshot, llm_rag, llm_rag_fewshot), modele, prompt_version, toxicity_type (saine, toxique_moralement, toxique_juridiquement), level_pct (0–100), justification, sources_citees, is_gold (optionnel : uniquement après relecture humaine), annotateur, date ; UNIQUE (clause_id, source, modele, prompt_version) |
| `reference_juridique` | `LegalReference` | ref_id (PK), type (article / valeur), nom, texte, valeur, unite, date_debut, date_fin, source_url, vector_id |
| `controle_qualite` | `QualityCheck` | controle_id (PK), entite (document / clause / contrat), entite_id, dimension (completude, exactitude, coherence, unicite, validite, tracabilite), regle, severite (bloquant / avertissement), message, date |
| *Vue* `v_verdict_document` | — | document_id, label_dataset, source, nb_clauses, nb_clauses_toxiques, niveau_max, niveau_moyen, type_verdict |

Contraintes : clés étrangères avec suppression en cascade, `CHECK` sur les énumérations et sur `level_pct` (0–100), index sur les clés étrangères.

### A.2 Entrepôt (schéma en étoile, schéma SQL `dwh`)

**Faits**
- `fact_toxicite_clause` (grain : clause × source) — clés : clause_key, document_key, methode_key, toxicite_key, date_key — mesures : level_pct, is_toxique (**aucune mesure de référence au niveau clause**).
- `fact_verdict_document` (grain : document × méthode) — clés : document_key, methode_key, date_key — mesures : niveau_max, niveau_moyen, nb_clauses_toxiques, is_toxique_pred, is_toxique_ref (= étiquette du dossier), is_correct.
- `fact_contrat` (grain : un contrat) — clés : document_key, employeur_key, date_debut_key — mesures : salaire_base_brut_mensuel_tp, taux_horaire_brut, ratio_smic, part_variable_pct, duree_hebdo_h, essai_duree_jours, preavis_jours, jours_conges, nb_clauses, nb_clauses_toxiques, completude_pct, is_sous_smic.

**Dimensions** : `dim_document` (document_key, contract_type, origine, label_dataset, file_format, split, group_id) · `dim_employeur` (employeur_key, secteur, taille, region) · `dim_clause` (clause_key, type_clause, theme, position) · `dim_methode` (methode_key, source, modele) · `dim_toxicite` (toxicite_key, toxicity_type, tranche_niveau) · `dim_date` (date_key, date, mois, trimestre, annee).

Les métriques de document (précision, rappel, F1) se calculent par requête sur `fact_verdict_document`.

## Annexe B — Paramètres de configuration (`.env.example`)

```
DATABASE_URL=postgresql://user:password@localhost:5432/etics
GROQ_API_KEY=
GROQ_MODEL_INGESTION=openai/gpt-oss-20b
GROQ_MODEL_DETECTION=openai/gpt-oss-120b
GROQ_MAX_RETRIES=5
GROQ_TOKENS_PER_MINUTE=6000
LLM_MAX_CALLS_PER_RUN=200
LLM_TOKEN_BUDGET=150000
LLM_CACHE_DIR=data/llm_cache
OCR_ENABLED=false
LEGAL_PDF_DIR=data/legal
LABEL_FOLDERS=toxique,non_toxique
GROQ_MODEL_CHAT=openai/gpt-oss-20b
CHAT_MAX_HISTORY_TURNS=6
CHAT_MAX_CONTEXT_CHUNKS=8
CHAT_MIN_RETRIEVAL_SCORE=0.0
CHROMA_PATH=data/chroma
EMBEDDING_MODEL=intfloat/multilingual-e5-base
DATA_DIR=data
LOG_LEVEL=INFO
```

## Annexe C — Contrat de l'API pour l'interface (`/api/v1`)

| Méthode et chemin | Rôle |
|---|---|
| `GET /documents?split=&type=&origine=` | liste paginée (id, nom, type de contrat, split, étiquette du dossier, niveau max, verdict prédit, complétude) |
| `GET /documents/{id}` | document et champs du contrat (employeur, durée, essai, préavis, salaire normalisé, ratio SMIC, statut de chiffrage, citations) |
| `GET /documents/{id}/clauses?source=` | clauses ordonnées avec, pour la source choisie, type de toxicité, niveau %, justification, sources citées |
| `GET /documents/{id}/verdict` | verdict du document par méthode |
| `POST /clauses/{id}/review` | correction humaine optionnelle : type, niveau, commentaire |
| `GET /metrics?split=` | métriques **au niveau document** par méthode : matrice de confusion, précision, rappel, F1, AUC, ventilation par origine |
| `POST /documents` | import d'un fichier et ingestion (simulation possible) |
| `POST /chat` | question (+ `document_id` optionnel, historique récent) → `answerable`, `answer`, `citations` (clause / article / champ, avec identifiant et extrait) |
| `GET /health` | état de l'API, de la base et du quota LLM restant |

Toute réponse renvoie les champs de traçabilité (`source`, `modele`, `prompt_version`). Les textes exposés sont les textes **anonymisés**.