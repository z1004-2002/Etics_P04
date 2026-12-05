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
Filtres : `split` (`train|dev|test`), `type` (`CDI|CDD|stage|alternance|temps_partiel`), `origine` (`reel|modele|genere`), `source` (méthode servant au niveau affiché), `limit` (1–200, défaut 50), `offset`.
Réponse : `{items, total, limit, offset}` ; chaque item : `id, filename, contract_type, origin, label_dataset, split, completeness_pct, max_level, predicted_toxic`.
`max_level` et `predicted_toxic` sont `null` tant qu'aucune détection n'a tourné. `label_dataset` est l'étiquette du dossier (vérité terrain **du document**).

### `GET /documents/{id}`
Document + `contract` (champs structurés normalisés ; citations dans `contract.details.citations`).

### `GET /documents/{id}/clauses?source=`
Clauses ordonnées (`id, position, title, type, text, assessments[]`). Avec `source`, seules les évaluations de cette méthode ; sans, toutes. Une évaluation : `source, modele, prompt_version, toxicity_type, level, justification, cited_sources, is_gold, annotator`.

### `GET /documents/{id}/verdict`
Un verdict par méthode : `source, modele, prompt_version, max_level, mean_level, nb_clauses, nb_flagged, is_toxic`. `is_toxic` = `max_level ≥ VERDICT_THRESHOLD_LEVEL` (seuil provisoire).

### `POST /clauses/{id}/review`
Corps : `{toxicity_type, level, comment, annotator?}`. Crée une **nouvelle** ligne `source=annotation`, `is_gold=true` ; n'écrase jamais rien. Relecture facultative : ne pas la présenter comme une vérité terrain complète.

### `GET /metrics?split=dev|test[&confirm_test=true]`
Métriques **au niveau document**, une entrée par méthode : `confusion{tp,fp,fn,tn,precision,recall,f1,accuracy}`, `roc_auc`, `pr_auc`, `threshold`, `documents_scored / documents_in_split`, `by_origin[]`, `by_contract_type[]`. Valeurs `null` si non calculables. `split=test` exige `confirm_test=true` (mesure unique) ; sinon 409. Aucune métrique de justesse au niveau clause n'existe.

### `POST /documents?filename=&mode=reel|simulation&analyze=true`
Corps = octets du fichier (PDF, DOCX, TXT), taille max `UPLOAD_MAX_MB`.
Réponse : `{status, filename, sha256, analysis?}`. `simulation` contrôle le fichier sans rien écrire. En `reel`, le fichier est rangé dans `dataset/new` puis analysé (une analyse à la fois ; compter plusieurs secondes à minutes) ; `analysis = {status, document_id, message, warning}`, `status` ∈ `accepte|doublon|rejete|non_traite`.
Exemple : `curl -X POST --data-binary @contrat.pdf "http://localhost:8001/api/v1/documents?filename=contrat.pdf&mode=simulation"`.

## Pas encore disponible

`POST /chat` (assistant) : module M19.
