-- Rechargement complet de l'entrepôt depuis les tables opérationnelles (idempotent) :
-- vider puis reconstruire, dans la même transaction. Les tables sources ne sont pas qualifiées
-- (search_path de la connexion) ; les tables cibles sont dans le schéma `dwh`.

TRUNCATE dwh.fact_toxicite_clause, dwh.fact_verdict_document, dwh.fact_contrat,
    dwh.dim_document, dwh.dim_employeur, dwh.dim_clause, dwh.dim_methode,
    dwh.dim_toxicite, dwh.dim_date RESTART IDENTITY;

INSERT INTO dwh.dim_document (document_id, contract_type, origine, label_dataset, file_format,
    split, group_id)
SELECT document_id, contract_type, origine, label_dataset, file_format, split, group_id
FROM document;

INSERT INTO dwh.dim_employeur (secteur, taille, region)
SELECT DISTINCT employeur_secteur, employeur_taille, employeur_region FROM contrat;

INSERT INTO dwh.dim_clause (clause_id, type_clause, theme, position)
SELECT clause_id, type_clause, theme, position FROM clause;

INSERT INTO dwh.dim_methode (source, modele, prompt_version)
SELECT DISTINCT source, modele, prompt_version FROM toxicite;

INSERT INTO dwh.dim_toxicite (toxicity_type, tranche_niveau)
SELECT t.toxicity_type, b.tranche
FROM (VALUES ('saine'), ('toxique_moralement'), ('toxique_juridiquement')) AS t (toxicity_type)
CROSS JOIN (VALUES ('0-30'), ('31-70'), ('71-100')) AS b (tranche);

INSERT INTO dwh.dim_date (date_key, date, mois, trimestre, annee)
SELECT to_char(d, 'YYYYMMDD')::integer, d, EXTRACT(MONTH FROM d)::integer,
    EXTRACT(QUARTER FROM d)::integer, EXTRACT(YEAR FROM d)::integer
FROM (
    SELECT date::date AS d FROM toxicite
    UNION
    SELECT date_debut FROM contrat WHERE date_debut IS NOT NULL
) AS dates;

INSERT INTO dwh.fact_toxicite_clause (clause_key, document_key, methode_key, toxicite_key,
    date_key, level_pct, is_toxique)
SELECT dc.clause_key, dd.document_key, dm.methode_key, dt.toxicite_key,
    to_char(t.date::date, 'YYYYMMDD')::integer, t.level_pct, t.toxicity_type <> 'saine'
FROM toxicite t
JOIN clause c ON c.clause_id = t.clause_id
JOIN dwh.dim_clause dc ON dc.clause_id = c.clause_id
JOIN dwh.dim_document dd ON dd.document_id = c.document_id
JOIN dwh.dim_methode dm ON (dm.source, dm.modele, dm.prompt_version)
    = (t.source, t.modele, t.prompt_version)
JOIN dwh.dim_toxicite dt ON dt.toxicity_type = t.toxicity_type
    AND dt.tranche_niveau = CASE WHEN t.level_pct <= 30 THEN '0-30'
        WHEN t.level_pct <= 70 THEN '31-70' ELSE '71-100' END;

INSERT INTO dwh.fact_verdict_document (document_key, methode_key, date_key, niveau_max,
    niveau_moyen, nb_clauses_toxiques, is_toxique_pred, is_toxique_ref, is_correct)
SELECT dd.document_key, dm.methode_key, to_char(MAX(t.date)::date, 'YYYYMMDD')::integer,
    MAX(t.level_pct), AVG(t.level_pct),
    COUNT(*) FILTER (WHERE t.toxicity_type <> 'saine'),
    COUNT(*) FILTER (WHERE t.toxicity_type <> 'saine') > 0,
    d.label_dataset = 'toxique',
    (COUNT(*) FILTER (WHERE t.toxicity_type <> 'saine') > 0) = (d.label_dataset = 'toxique')
FROM toxicite t
JOIN clause c ON c.clause_id = t.clause_id
JOIN document d ON d.document_id = c.document_id
JOIN dwh.dim_document dd ON dd.document_id = d.document_id
JOIN dwh.dim_methode dm ON (dm.source, dm.modele, dm.prompt_version)
    = (t.source, t.modele, t.prompt_version)
GROUP BY dd.document_key, dm.methode_key, d.label_dataset;

INSERT INTO dwh.fact_contrat (document_key, employeur_key, date_debut_key,
    salaire_base_brut_mensuel_tp, taux_horaire_brut, ratio_smic, part_variable_pct,
    duree_hebdo_h, essai_duree_jours, preavis_jours, jours_conges, nb_clauses,
    nb_clauses_toxiques, completude_pct, is_sous_smic)
SELECT dd.document_key, de.employeur_key,
    CASE WHEN k.date_debut IS NULL THEN NULL ELSE to_char(k.date_debut, 'YYYYMMDD')::integer END,
    k.salaire_base_brut_mensuel_tp, k.taux_horaire_brut, k.ratio_smic, k.part_variable_pct,
    k.duree_hebdo_h, k.essai_duree_jours, k.preavis_jours, k.jours_conges,
    (SELECT COUNT(*) FROM clause c WHERE c.document_id = k.document_id),
    -- clauses signalées (non saines) par au moins une méthode
    (SELECT COUNT(DISTINCT c.clause_id) FROM clause c
        JOIN toxicite t ON t.clause_id = c.clause_id
        WHERE c.document_id = k.document_id AND t.toxicity_type <> 'saine'),
    k.completude_pct,
    k.ratio_smic < 1
FROM contrat k
JOIN dwh.dim_document dd ON dd.document_id = k.document_id
JOIN dwh.dim_employeur de ON (de.secteur, de.taille, de.region)
    IS NOT DISTINCT FROM (k.employeur_secteur, k.employeur_taille, k.employeur_region);
