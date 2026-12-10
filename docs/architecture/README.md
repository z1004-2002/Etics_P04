# Diagrammes d'architecture

- `couches.png` — architecture en couches (Clean Architecture) : `domain` ← `application` ← `infrastructure` / `interfaces`, `container.py` (composition root), frontend hors `src/etics`. Voir [ADR 0001](../adr/0001-clean-architecture.md).
- `flux_ingestion.png` — flux de traitement d'un contrat : collecte → extraction texte → anonymisation → extraction LLM → validation (acceptation ou rejet motivé) → contrôle qualité → base PostgreSQL → (détection → évaluation) et → entrepôt.
- `modele_donnees_bd.png` — schéma relationnel de la base PostgreSQL (Annexe A.1 du cahier des charges), capture du diagramme interactif de [`frontend/app/BaseDonnees.dc.html`](../../frontend/app/BaseDonnees.dc.html).
- `modele_donnees_dwh.png` — schéma en étoile de l'entrepôt (Annexe A.2), même page.

Aucun diagramme n'est généré par le code à l'exécution : ce sont des captures figées, à régénérer manuellement si le schéma change (`make ui`, ouvrir `BaseDonnees.dc.html`, ou relancer les pages Cytoscape ad hoc utilisées pour `couches.png`/`flux_ingestion.png`).
