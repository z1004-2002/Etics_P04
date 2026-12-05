# ADR 0003 — Une seule table de toxicité, fusionnant toutes les méthodes

**Statut** : acceptée.

**Contexte** : la toxicité est produite par plusieurs méthodes (règles, embeddings, 4 variantes LLM, annotation humaine). Une table par méthode compliquerait les comparaisons, l'entrepôt et l'API.

**Décision** : une table `toxicite` (une ligne par clause × `source` × `modele` × `prompt_version`, clé unique sur ce quadruplet). Le type (`saine`, `toxique_moralement`, `toxique_juridiquement`) et le niveau 0–100 sont communs ; `source` distingue la méthode. Les relectures humaines sont des lignes `source = annotation`, `is_gold = true`, jamais des mises à jour.

**Conséquences** : comparer des méthodes = filtrer sur `source` ; relancer une méthode ne recrée pas de doublon ; une correction humaine ne détruit pas la sortie du modèle. La vérité terrain reste l'étiquette **du document** (dossier) : la table ne contient aucune mesure de justesse au niveau clause.
