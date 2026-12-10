# Points d'amélioration futurs (M17)

Liste des limites connues et des réglages non encore calibrés, constatés dans le code et les résultats réels ;
aucun point ci-dessous n'est une estimation — chacun est sourcé (fichier, commande ou résultat de mesure).

## Données et évaluation

- **Jeux `dev`/`test` restreints à 20 documents chacun** : les intervalles de confiance à 95 % sont larges (ex.
  rappel confirmé sur `test` : 0,40 [0,10 ; 0,70]). Élargir le corpus réel est la priorité la plus directe pour
  resserrer ces intervalles et fiabiliser la comparaison entre méthodes.
- **Rappel faible (0,40) de la méthode retenue (`llm_rag_fewshot/gpt-oss-120b`) sur `test`** : 6 documents toxiques
  sur 10 non détectés (aucun à score nul : le signal existe mais reste sous le seuil 85). Pistes : revoir le seuil
  sur un jeu `dev` élargi, enrichir les exemples `few-shot`, ou enrichir la couverture du référentiel juridique
  indexé.
- **Prompt d'extraction `extraction_v1`** : une version `extraction_v2` est prévue (voir état du projet) une fois
  qu'une première mesure d'exactitude par champ (`etics extraction accuracy`) aura été faite par l'équipe sur un
  échantillon plus large que celui déjà vérifié.
- **Colonne `origine`** jamais renseignée à l'ingestion à ce jour : la ventilation par origine (`etics dataset
  report`, et le témoin anti-raccourci `etics dataset shortcuts`) reste incomplète tant qu'elle ne l'est pas.

## Seuils et calibrage (jamais de valeur devinée : tout reste explicitement vide tant que non sourcé)

- `config/detection.yaml` : `trial_period.max_days` et `non_concurrence.max_months` sont `null` (`TODO(équipe)`) —
  le niveau 1 (`--method rules`) reste désactivé pour ces deux règles tant qu'une valeur sourcée n'est pas choisie.
- `NEAR_DUPLICATE_NGRAM` / `NEAR_DUPLICATE_THRESHOLD` (défauts 3 et 0,8) : non calibrés, à ajuster en observant les
  groupes de quasi-doublons réellement détectés.
- `SHORTCUT_MAX_ACCURACY` (défaut 0,75) : non calibré.
- `config/quality.yaml` : mentions obligatoires par type de contrat encore vides, à renseigner par l'équipe.

## Anonymisation (M4)

- Non couverts par les expressions régulières actuelles : adresses postales, dates de naissance, noms sans
  civilité. Un contrat réel contenant ces informations sous une forme non reconnue les laisse non anonymisées.

## Documentation et schémas

- `docs/architecture/couches.png` et `flux_ingestion.png` sont des captures figées (pages Cytoscape ad hoc), pas
  générées par le code : à régénérer manuellement si l'architecture ou le pipeline changent.
- Le rapport LaTeX (`rapport/`) a sa propre section « Discussion » qui reprend ces points pour la soutenance ;
  tenir les deux synchronisés si l'un évolue.

## Perspectives (hors périmètre immédiat)

- Étendre la même chaîne (extraction structurée, contrôle de qualité, détection LLM vérifiable) à d'autres
  contrats de la vie en société (assurance, bail, crédit, abonnement), mentionnés dans le sujet du projet mais
  hors périmètre des contrats de travail traités ici.
