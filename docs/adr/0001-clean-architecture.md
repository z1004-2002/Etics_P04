# ADR 0001 — Clean Architecture appliquée par outil

**Statut** : acceptée.

**Contexte** : le projet combine extraction, LLM, base, recherche vectorielle, ML, CLI et API. Les fournisseurs (Groq, ChromaDB, PostgreSQL) peuvent changer, et les tests ne doivent jamais appeler un vrai LLM.

**Décision** : quatre couches, `domain` ← `application` ← `infrastructure` / `interfaces`. Le domaine n'utilise que la bibliothèque standard ; l'application définit cas d'usage, ports (`typing.Protocol`) et DTO ; l'infrastructure fournit les adaptateurs ; `container.py` est le seul endroit qui les instancie (injection par constructeur). La règle est vérifiée par import-linter dans `make check`, pas seulement par convention.

**Conséquences** : les cas d'usage se testent avec des faux adaptateurs (`tests/fakes/`) ; changer de LLM ou de base ne touche que l'infrastructure ; plus de fichiers et de conversions (DTO, mapping SQL) qu'un script direct, coût accepté pour la testabilité.
