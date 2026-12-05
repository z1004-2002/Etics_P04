"""Dépôt d'ingestion : document, clauses et contrat en une seule transaction."""

import logging

from sqlalchemy import Engine, text

from etics.application.dto import IngestedDocument
from etics.infrastructure.persistence import mapping

logger = logging.getLogger(__name__)

_INSERT_DOCUMENT = text(
    """
    INSERT INTO document (filename, source_url, origine, label_dataset, label_source, group_id,
        contract_type, file_format, sha256, nb_pages, ocr_used, text_clean, split, collected_at)
    VALUES (:filename, :source_url, :origine, :label_dataset, :label_source, :group_id,
        :contract_type, :file_format, :sha256, :nb_pages, :ocr_used, :text_clean, :split,
        :collected_at)
    ON CONFLICT (sha256) DO NOTHING
    RETURNING document_id
    """
)
_INSERT_CLAUSE = text(
    """
    INSERT INTO clause (document_id, position, title, text, theme, type_clause, page, details)
    VALUES (:document_id, :position, :title, :text, :theme, :type_clause, :page,
        CAST(:details AS jsonb))
    """
)
_INSERT_CONTRACT = text(
    """
    INSERT INTO contrat (document_id, employeur_nom, intitule_poste, date_debut, date_fin,
        essai_duree_jours, preavis_jours, duree_hebdo_h, forfait_jours, jours_conges, brut_ou_net,
        salaire_base_brut_mensuel_tp, taux_horaire_brut, part_variable_pct, ratio_smic,
        statut_chiffrage, completude_pct, details)
    VALUES (:document_id, :employeur_nom, :intitule_poste, :date_debut, :date_fin,
        :essai_duree_jours, :preavis_jours, :duree_hebdo_h, :forfait_jours, :jours_conges,
        :brut_ou_net, :salaire_base_brut_mensuel_tp, :taux_horaire_brut, :part_variable_pct,
        :ratio_smic, :statut_chiffrage, :completude_pct, CAST(:details AS jsonb))
    """
)
_INSERT_FINDING = text(
    """
    INSERT INTO controle_qualite (entite, entite_id, dimension, regle, severite, message)
    VALUES ('document', :document_id, :dimension, :regle, :severite, :message)
    """
)
_FIND_BY_SHA256 = text("SELECT document_id FROM document WHERE sha256 = :sha256")


class PostgresIngestionRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def find_document_id_by_sha256(self, sha256: str) -> int | None:
        with self._engine.connect() as connection:
            return connection.execute(_FIND_BY_SHA256, {"sha256": sha256}).scalar()

    def save(self, ingested: IngestedDocument) -> int:
        """Idempotent : un `sha256` déjà présent renvoie l'identifiant existant sans rien écrire."""
        with self._engine.begin() as connection:
            inserted = connection.execute(
                _INSERT_DOCUMENT, mapping.document_params(ingested.document)
            ).scalar()
            if inserted is None:
                existing = connection.execute(
                    _FIND_BY_SHA256, {"sha256": ingested.document.sha256}
                ).scalar_one()
                logger.info("Document déjà présent (id=%s), aucune écriture.", existing)
                return int(existing)
            document_id = int(inserted)
            if ingested.clauses:
                connection.execute(_INSERT_CLAUSE, mapping.ingested_clauses(ingested, document_id))
            connection.execute(
                _INSERT_CONTRACT, mapping.contract_params(ingested.contract, document_id)
            )
            if ingested.findings:
                connection.execute(_INSERT_FINDING, mapping.finding_params(ingested, document_id))
            return document_id
