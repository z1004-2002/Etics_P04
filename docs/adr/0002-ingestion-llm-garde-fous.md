# ADR 0002 — Ingestion pilotée par le LLM, avec garde-fous

**Statut** : acceptée.

**Contexte** : les contrats sont hétérogènes (PDF, DOCX, scans) ; des règles pures ne structurent pas des clauses variées. Mais un LLM peut inventer, et les contrats peuvent être réels (données personnelles, quotas limités).

**Décision** : le LLM reçoit **uniquement** le texte anonymisé (M4), en paragraphes numérotés, et renvoie des identifiants de paragraphes et des champs avec citation exacte. Le code reconstruit le texte des clauses, calcule salaire, taux horaire et statut de chiffrage, et valide : schéma, paragraphes existants, citation retrouvée, plausibilité ; une réparation, sinon rejet motivé. Un appel par document (par morceaux si long), cache disque, plafonds `LLM_MAX_CALLS_PER_RUN` / `LLM_TOKEN_BUDGET`, `--dry-run` obligatoire avant tout appel. Prompts versionnés dans `prompts/`.

**Conséquences** : le LLM ne peut ni écrire une clause ni décider d'un chiffre ; un rejet est préférable à une donnée devinée (`None` + statut explicite) ; l'extraction reste reproductible grâce au cache. Les documents mal extraits sont rejetés avec motif au lieu d'être chargés.
