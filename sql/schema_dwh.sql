-- Entrepôt ETICS (annexe A.2) : schéma en étoile dans le schéma SQL `dwh`. Idempotent.
-- Aucune mesure de référence au niveau clause : la seule référence est l'étiquette de dossier,
-- portée par le document (fact_verdict_document.is_toxique_ref).

CREATE SCHEMA IF NOT EXISTS dwh;

CREATE TABLE IF NOT EXISTS dwh.dim_document (
    document_key  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id   INTEGER NOT NULL UNIQUE,
    contract_type TEXT,
    origine       TEXT,
    label_dataset TEXT,
    file_format   TEXT,
    split         TEXT,
    group_id      TEXT
);

CREATE TABLE IF NOT EXISTS dwh.dim_employeur (
    employeur_key INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    secteur       TEXT,
    taille        TEXT,
    region        TEXT
);

CREATE TABLE IF NOT EXISTS dwh.dim_clause (
    clause_key  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    clause_id   INTEGER NOT NULL UNIQUE,
    type_clause TEXT,
    theme       TEXT,
    position    INTEGER
);

CREATE TABLE IF NOT EXISTS dwh.dim_methode (
    methode_key    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source         TEXT NOT NULL,
    modele         TEXT NOT NULL,
    prompt_version TEXT NOT NULL,
    UNIQUE (source, modele, prompt_version)
);

CREATE TABLE IF NOT EXISTS dwh.dim_toxicite (
    toxicite_key   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    toxicity_type  TEXT NOT NULL,
    tranche_niveau TEXT NOT NULL,
    UNIQUE (toxicity_type, tranche_niveau)
);

CREATE TABLE IF NOT EXISTS dwh.dim_date (
    date_key   INTEGER PRIMARY KEY,
    date       DATE NOT NULL UNIQUE,
    mois       INTEGER NOT NULL,
    trimestre  INTEGER NOT NULL,
    annee      INTEGER NOT NULL
);

-- Grain : clause × méthode.
CREATE TABLE IF NOT EXISTS dwh.fact_toxicite_clause (
    clause_key   INTEGER NOT NULL REFERENCES dwh.dim_clause (clause_key),
    document_key INTEGER NOT NULL REFERENCES dwh.dim_document (document_key),
    methode_key  INTEGER NOT NULL REFERENCES dwh.dim_methode (methode_key),
    toxicite_key INTEGER NOT NULL REFERENCES dwh.dim_toxicite (toxicite_key),
    date_key     INTEGER NOT NULL REFERENCES dwh.dim_date (date_key),
    level_pct    INTEGER NOT NULL,
    is_toxique   BOOLEAN NOT NULL,
    PRIMARY KEY (clause_key, methode_key)
);

-- Grain : document × méthode. `is_toxique_pred` = au moins une clause non saine (aucun seuil de
-- niveau) ; les métriques avec seuil choisi sur dev sont calculées par `etics evaluate`.
CREATE TABLE IF NOT EXISTS dwh.fact_verdict_document (
    document_key        INTEGER NOT NULL REFERENCES dwh.dim_document (document_key),
    methode_key         INTEGER NOT NULL REFERENCES dwh.dim_methode (methode_key),
    date_key            INTEGER NOT NULL REFERENCES dwh.dim_date (date_key),
    niveau_max          INTEGER NOT NULL,
    niveau_moyen        NUMERIC NOT NULL,
    nb_clauses_toxiques INTEGER NOT NULL,
    is_toxique_pred     BOOLEAN NOT NULL,
    is_toxique_ref      BOOLEAN,
    is_correct          BOOLEAN,
    PRIMARY KEY (document_key, methode_key)
);

-- Grain : un contrat.
CREATE TABLE IF NOT EXISTS dwh.fact_contrat (
    document_key                 INTEGER PRIMARY KEY REFERENCES dwh.dim_document (document_key),
    employeur_key                INTEGER NOT NULL REFERENCES dwh.dim_employeur (employeur_key),
    date_debut_key               INTEGER REFERENCES dwh.dim_date (date_key),
    salaire_base_brut_mensuel_tp NUMERIC,
    taux_horaire_brut            NUMERIC,
    ratio_smic                   NUMERIC,
    part_variable_pct            NUMERIC,
    duree_hebdo_h                NUMERIC,
    essai_duree_jours            INTEGER,
    preavis_jours                INTEGER,
    jours_conges                 NUMERIC,
    nb_clauses                   INTEGER NOT NULL,
    nb_clauses_toxiques          INTEGER NOT NULL,
    completude_pct               NUMERIC,
    is_sous_smic                 BOOLEAN
);
