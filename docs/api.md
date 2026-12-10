# Guide de l'API ETICS (pour le front)

Base : `http://localhost:8001/api/v1` (`make api`). Contrat complet : [openapi.json](openapi.json) (`make openapi`) ; Swagger sur `/docs`.
L'API est **mince** : aucune logique métier, elle appelle les cas d'usage. Les textes de clauses sont **anonymisés**.

## Conventions

- JSON partout, sauf l'import (corps brut du fichier).
- Absence d'information = `null` (jamais une valeur devinée). Un front doit afficher « non renseigné », pas 0.
- Chaque résultat de toxicité porte `source`, `modele`, `prompt_version` : à afficher pour la traçabilité.
- Niveau de toxicité : entier 0–100 ; types : `saine`, `toxique_moralement`, `toxique_juridiquement`.
- CORS : activé seulement si `CORS_ORIGINS` est renseigné (origines séparées par des virgules).

## Erreurs

Format unique : `{"error": {"code": "...", "message": "..."}}`.

| HTTP | `code` | Cas |
|---|---|---|
| 404 | `not_found` | document ou clause inexistant |
| 422 | `upload_rejected`, `extraction_rejected`, `invalid_value` | fichier refusé, extraction rejetée, valeur invalide (paramètre mal formé inclus) |
| 409 | `evaluation_refused` | fuite de données entre splits, classe absente, `test` sans confirmation |
| 429 | `llm_budget_exceeded` | plafond d'appels ou de jetons atteint |
| 503 | `llm_unavailable`, `configuration` | LLM injoignable, base ou clé non configurée |
| 400 | `error` | autre erreur métier |

## Routes

### `GET /health`
`{status, database, llm:{backend, model, max_calls_per_run, token_budget}}` — limites configurées, pas le quota restant.

### `GET /documents`
Filtres : `split` (`train|dev|test`), `type` (`CDI|CDD|stage|alternance|temps_partiel`), `origine` (`reel|modele|genere`), `source` (méthode servant au niveau affiché), `verdict` (type de toxicité de la clause au niveau max), `level_min`/`level_max` (0–100), `disagreement_only` (bool), `search` (sous-chaîne du nom de fichier), `sort` (`max_level`), `order` (`asc|desc`, défaut `desc`), `limit` (1–200, défaut 50), `offset`.
Réponse : `{items, total, limit, offset, stats}` ; chaque item : `id, filename, contract_type, origin, label_dataset, split, completeness_pct, max_level, verdict_type, nb_toxic_clauses, predicted_toxic`.
`max_level` et `predicted_toxic` sont `null` tant qu'aucune détection n'a tourné. `label_dataset` est l'étiquette du dossier (vérité terrain **du document**).
`stats` (`total_documents, unverified_clauses, verdict_mismatch, disagreement_clauses`) est **global**, non affecté par les filtres (compteurs d'en-tête du front).

### `GET /documents/export.csv`
CSV des documents, mêmes filtres que `GET /documents` (sans pagination, plafonné à 5000 lignes).

### `GET /documents/{id}`
Document + `contract` (champs structurés normalisés ; citations dans `contract.details.citations`).

### `GET /documents/{id}/clauses?source=`
Clauses ordonnées (`id, position, title, type, text, assessments[]`). Avec `source`, seules les évaluations de cette méthode ; sans, toutes. Une évaluation : `source, modele, prompt_version, toxicity_type, level, justification, cited_sources, is_gold, annotator`.

### `GET /documents/{id}/verdict`
Un verdict par méthode : `source, modele, prompt_version, max_level, mean_level, nb_clauses, nb_flagged, is_toxic`. `is_toxic` = `max_level ≥ VERDICT_THRESHOLD_LEVEL` (seuil provisoire).

### `POST /clauses/{id}/review`
Corps : `{toxicity_type, level, comment, annotator?}`. Crée une **nouvelle** ligne `source=annotation`, `is_gold=true` ; n'écrase jamais rien. Relecture facultative : ne pas la présenter comme une vérité terrain complète.

### `GET /disagreements?unverified_only=&limit=&offset=`
Clauses où au moins deux méthodes (hors correction humaine) divergent (type de toxicité différent, ou écart de niveau ≥ `DISAGREEMENT_MIN_GAP`), non vérifiées d'abord puis par écart décroissant.
Réponse : `{items, total, limit, offset}` ; chaque item : `clause_id, document_id, filename, clause_title, clause_text, levels{"source/modele/version": niveau}, gap, nb_types, verified`. `verified` = une correction humaine (`source=annotation`) existe déjà pour cette clause.

### `GET /disagreements/export.csv`
CSV des désaccords, même filtre `unverified_only` (plafonné à 5000 lignes).

### `GET /metrics?split=dev|test[&confirm_test=true]`
Métriques **au niveau document**, une entrée par méthode : `confusion{tp,fp,fn,tn,precision,recall,f1,accuracy}`, `roc_auc`, `pr_auc`, `nb_calls`, `threshold`, `documents_scored / documents_in_split`, `precision_ci/recall_ci/f1_ci/roc_auc_ci/pr_auc_ci` (intervalle de confiance à 95 % par rééchantillonnage de documents, `{lower, upper}` ou `null`), `false_negatives[]` (documents `toxique` sans clause signalée), `flagged_in_non_toxic[]` (documents `non_toxique` avec une clause signalée — ces deux listes sont à relire, pas une mesure), `by_origin[]`, `by_contract_type[]` (chaque groupe porte aussi `roc_auc`). Valeurs `null` si non calculables. `split=test` exige `confirm_test=true` (mesure unique) ; sinon 409. Aucune métrique de justesse au niveau clause n'existe.

### `POST /chat`
Chatbot ancré (M19), **sans état serveur** : le front renvoie les derniers tours à chaque appel, rien n'est stocké côté serveur (sauf le journal des jetons, sans texte de contrat).
Corps : `{question, document_id?, history?: [{role, content}]}`. `document_id` fourni → contexte = clauses les plus proches de la question (e5) + champs du contrat (jamais `label_dataset`) ; sans `document_id` → contexte = articles du référentiel juridique (M7, `etics reference load`).
Réponse : `{answerable, answer, citations: [{kind: "clause"|"article"|"field", id}]}`. Toute citation est vérifiée par le code contre le contexte réellement fourni (une réparation, sinon `answerable=false`) ; sans source pertinente (score sous `CHAT_MIN_RETRIEVAL_SCORE`), `answerable=false` sans appel au LLM. Une réponse acceptée porte toujours la mention fixe « Information, pas un avis juridique. ». CLI équivalente : `etics chat ask "<question>" [--document ID] [--dry-run]`.

### `POST /documents?filename=&mode=reel|simulation&analyze=true`
Corps = octets du fichier (PDF, DOCX, TXT), taille max `UPLOAD_MAX_MB`.
Réponse : `{status, filename, sha256, analysis?}`. `simulation` contrôle le fichier sans rien écrire. En `reel`, le fichier est rangé dans `dataset/new` puis analysé (une analyse à la fois ; compter plusieurs secondes à minutes) ; `analysis = {status, document_id, message, warning, verdict_is_toxic, verdict_level, nb_clauses, findings[]}`, `status` ∈ `accepte|doublon|rejete|non_traite`. Un document `accepte` est aussitôt détecté par la méthode de production (`llm_rag_fewshot/gpt-oss-120b`, ADR 0004) : `verdict_is_toxic`/`verdict_level` portent le verdict document, `findings[] = [{position, toxicity_type, level, justification}]` les clauses non saines. Un document `doublon` n'est pas redétecté (ces champs restent `null`/vides) ; la méthode ne traite ici que ce document précis, indépendamment des splits `train`/`dev`/`test`.
Exemple : `curl -X POST --data-binary @contrat.pdf "http://localhost:8001/api/v1/documents?filename=contrat.pdf&mode=simulation"`.

