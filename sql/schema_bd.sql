-- Schéma PostgreSQL ETICS (annexe A.1) : 6 tables + 1 vue. Idempotent (IF NOT EXISTS).
-- Non qualifié : le schéma cible est choisi par le search_path de la connexion.

CREATE TABLE IF NOT EXISTS document (
    document_id   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    filename      TEXT NOT NULL,
    source_url    TEXT,
    origine       TEXT CHECK (origine IN ('reel', 'modele', 'genere')),
    label_dataset TEXT CHECK (label_dataset IN ('toxique', 'non_toxique')),
    label_source  TEXT CHECK (label_source IN ('dossier')),
    group_id      TEXT,
    contract_type TEXT CHECK (contract_type IN ('CDI', 'CDD', 'stage', 'alternance', 'temps_partiel')),
    file_format   TEXT NOT NULL,
    sha256        TEXT NOT NULL UNIQUE,
    nb_pages      INTEGER,
    ocr_used      BOOLEAN NOT NULL DEFAULT FALSE,
    text_clean    TEXT NOT NULL,
    split         TEXT CHECK (split IN ('train', 'dev', 'test')),
    collected_at  TIMESTAMPTZ,
    CHECK (label_dataset IS NULL OR label_source IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS clause (
    clause_id    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id  INTEGER NOT NULL REFERENCES document (document_id) ON DELETE CASCADE,
    position     INTEGER NOT NULL,
    title        TEXT,
    text         TEXT NOT NULL,
    theme        TEXT,
    type_clause  TEXT CHECK (type_clause IN (
        'non_concurrence', 'mobilite', 'exclusivite', 'confidentialite', 'dedit_formation',
        'propriete_intellectuelle', 'astreinte', 'teletravail', 'forfait', 'objectifs',
        'remuneration_variable', 'non_debauchage', 'delegation_pouvoirs')),
    page         INTEGER,
    details      JSONB NOT NULL DEFAULT '{}'::jsonb,
    UNIQUE (document_id, position)
);
CREATE INDEX IF NOT EXISTS idx_clause_document ON clause (document_id);

CREATE TABLE IF NOT EXISTS contrat (
    contrat_id                    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id                   INTEGER NOT NULL UNIQUE REFERENCES document (document_id) ON DELETE CASCADE,
    employeur_nom                 TEXT,
    employeur_secteur             TEXT,
    employeur_taille              TEXT,
    employeur_region              TEXT,
    intitule_poste                TEXT,
    statut                        TEXT,
    lieu_travail                  TEXT,
    mobilite                      TEXT,
    date_debut                    DATE,
    date_fin                      DATE,
    motif_cdd                     TEXT,
    convention_collective         TEXT,
    essai_duree_jours             INTEGER,
    preavis_jours                 INTEGER,
    duree_hebdo_h                 NUMERIC,
    forfait_jours                 BOOLEAN,
    teletravail                   TEXT,
    jours_conges                  NUMERIC,
    signe_complet                 BOOLEAN,
    brut_ou_net                   TEXT CHECK (brut_ou_net IN ('brut', 'net')),
    salaire_base_brut_mensuel_tp  NUMERIC,
    taux_horaire_brut             NUMERIC,
    part_variable_pct             NUMERIC,
    ratio_smic                    NUMERIC,
    statut_chiffrage              TEXT CHECK (statut_chiffrage IN (
        'chiffre_fixe', 'fourchette', 'renvoi_convention', 'non_precise', 'non_convertible')),
    completude_pct                NUMERIC CHECK (completude_pct BETWEEN 0 AND 100),
    details                       JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS toxicite (
    toxicite_id     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    clause_id       INTEGER NOT NULL REFERENCES clause (clause_id) ON DELETE CASCADE,
    source          TEXT NOT NULL CHECK (source IN (
        'annotation', 'regles', 'embeddings_ml', 'llm_zero', 'llm_fewshot', 'llm_rag',
        'llm_rag_fewshot')),
    modele          TEXT NOT NULL DEFAULT '',
    prompt_version  TEXT NOT NULL DEFAULT '',
    toxicity_type   TEXT NOT NULL CHECK (toxicity_type IN (
        'saine', 'toxique_moralement', 'toxique_juridiquement')),
    level_pct       INTEGER NOT NULL CHECK (level_pct BETWEEN 0 AND 100),
    justification   TEXT NOT NULL DEFAULT '',
    sources_citees  JSONB NOT NULL DEFAULT '[]'::jsonb,
    is_gold         BOOLEAN NOT NULL DEFAULT FALSE,
    annotateur      TEXT,
    date            TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (clause_id, source, modele, prompt_version)
);
CREATE INDEX IF NOT EXISTS idx_toxicite_clause ON toxicite (clause_id);

CREATE TABLE IF NOT EXISTS reference_juridique (
    ref_id      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    type        TEXT NOT NULL CHECK (type IN ('article', 'valeur')),
    nom         TEXT NOT NULL,
    texte       TEXT,
    valeur      NUMERIC,
    unite       TEXT,
    date_debut  DATE,
    date_fin    DATE,
    source_url  TEXT,
    vector_id   TEXT,
    UNIQUE NULLS NOT DISTINCT (type, nom, date_debut)
);

-- entite_id n'est pas une clé étrangère : l'entité visée peut être un document, une clause ou un contrat.
CREATE TABLE IF NOT EXISTS controle_qualite (
    controle_id  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    entite       TEXT NOT NULL CHECK (entite IN ('document', 'clause', 'contrat')),
    entite_id    INTEGER NOT NULL,
    dimension    TEXT NOT NULL CHECK (dimension IN (
        'completude', 'exactitude', 'coherence', 'unicite', 'validite', 'tracabilite')),
    regle        TEXT NOT NULL,
    severite     TEXT NOT NULL CHECK (severite IN ('bloquant', 'avertissement')),
    message      TEXT NOT NULL,
    date         TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_controle_entite ON controle_qualite (entite, entite_id);

-- Un clause est « toxique » dès que son type n'est pas « saine » (aucun seuil de niveau codé en dur).
CREATE OR REPLACE VIEW v_verdict_document AS
SELECT
    d.document_id,
    d.label_dataset,
    t.source,
    COUNT(DISTINCT c.clause_id)                                          AS nb_clauses,
    COUNT(DISTINCT c.clause_id) FILTER (WHERE t.toxicity_type <> 'saine') AS nb_clauses_toxiques,
    MAX(t.level_pct)                                                     AS niveau_max,
    AVG(t.level_pct)                                                     AS niveau_moyen,
    CASE
        WHEN BOOL_OR(t.toxicity_type = 'toxique_juridiquement') THEN 'toxique_juridiquement'
        WHEN BOOL_OR(t.toxicity_type = 'toxique_moralement') THEN 'toxique_moralement'
        ELSE 'saine'
    END                                                                  AS type_verdict
FROM document d
JOIN clause c ON c.document_id = d.document_id
JOIN toxicite t ON t.clause_id = c.clause_id
GROUP BY d.document_id, d.label_dataset, t.source;
