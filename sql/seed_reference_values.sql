-- Valeurs de référence (SMIC, durées maximales…) : chaque ligne cite sa période de validité
-- et son URL officielle (aucun seuil légal en dur dans le code).
-- Idempotent : la contrainte UNIQUE (type, nom, date_debut) ignore une ligne déjà présente.
--
-- SMIC horaire brut : revalorisations successives connues à la rédaction de ce fichier.
-- Au-delà de la dernière période (date_fin NULL), `etics recompute-ratios` laisse `ratio_smic`
-- vide plutôt que de deviner une valeur : l'équipe ajoute la ligne suivante dès qu'elle est
-- publiée (source : https://www.service-public.fr/particuliers/vosdroits/F2302).
INSERT INTO reference_juridique (type, nom, valeur, unite, date_debut, date_fin, source_url)
VALUES
    ('valeur', 'smic_horaire_brut', 11.27, 'EUR/h', DATE '2023-01-01', DATE '2023-04-30',
     'https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000046837578'),
    ('valeur', 'smic_horaire_brut', 11.52, 'EUR/h', DATE '2023-05-01', DATE '2023-10-31',
     'https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000047544589'),
    ('valeur', 'smic_horaire_brut', 11.65, 'EUR/h', DATE '2023-11-01', NULL,
     'https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000048357622')
ON CONFLICT DO NOTHING;

-- Durée maximale de la période d'essai (article L1221-19 du Code du travail, dans sa rédaction
-- issue de la loi n° 2008-596 du 25 juin 2008) : trois seuils selon la catégorie du salarié.
-- Non repris dans config/detection.yaml (une seule règle, une seule valeur) : à l'équipe de
-- choisir, pour `trial_period.max_days`, le seuil correspondant à la catégorie visée.
INSERT INTO reference_juridique (type, nom, valeur, unite, date_debut, date_fin, source_url)
VALUES
    ('valeur', 'essai_max_jours_ouvrier_employe', 60, 'jours', DATE '2008-06-27', NULL,
     'https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000006900826'),
    ('valeur', 'essai_max_jours_technicien_agent_maitrise', 90, 'jours', DATE '2008-06-27', NULL,
     'https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000006900826'),
    ('valeur', 'essai_max_jours_cadre', 120, 'jours', DATE '2008-06-27', NULL,
     'https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000006900826')
ON CONFLICT DO NOTHING;

-- Durée maximale de la clause de non-concurrence : volontairement absente. Le Code du travail
-- ne fixe aucun seuil nationale ; la limite retenue par les tribunaux dépend de la convention
-- collective et du cas d'espèce (durée "raisonnable" au regard de l'emploi). Ajouter une ligne
-- ici inventerait une règle légale qui n'existe pas (interdit par le cahier des charges, M14).
--
-- Application : psql "$DATABASE_URL" -f sql/seed_reference_values.sql
