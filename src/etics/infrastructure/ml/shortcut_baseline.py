"""Classifieur de référence (longueur, origine, type de contrat) : détecte les raccourcis."""

import logging
from collections.abc import Sequence

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from etics.application.dataset import UNKNOWN, DatasetDocument, ShortcutScore
from etics.domain.value_objects import LabelDataset

logger = logging.getLogger(__name__)
_MIN_FOLDS = 2


class SklearnShortcutBaseline:
    def __init__(self, *, cv_folds: int) -> None:
        self._cv_folds = cv_folds

    def evaluate(self, documents: Sequence[DatasetDocument], *, seed: int) -> ShortcutScore:
        features = _features(documents)
        labels = np.array([d.label is LabelDataset.TOXIC for d in documents], dtype=int)
        groups = np.array([d.group_id or f"document:{d.document_id}" for d in documents])
        names = _informative(documents)
        smallest_class = min(np.bincount(labels, minlength=2).tolist())
        folds = min(self._cv_folds, smallest_class)
        if folds < _MIN_FOLDS:
            logger.warning("Trop peu de documents par classe pour le contrôle de raccourcis.")
            return ShortcutScore(None, 0, names)
        pipeline = make_pipeline(
            DictVectorizer(), StandardScaler(with_mean=False), LogisticRegression(max_iter=1000)
        )
        splitter = StratifiedGroupKFold(n_splits=folds, shuffle=True, random_state=seed)
        predicted = cross_val_predict(pipeline, features, labels, groups=groups, cv=splitter)
        return ShortcutScore(float((predicted == labels).mean()), folds, names)


def _features(documents: Sequence[DatasetDocument]) -> list[dict[str, float | str]]:
    return [
        {
            "log_length": float(np.log1p(d.text_length)),
            "origin": d.origin or UNKNOWN,
            "contract_type": d.contract_type or UNKNOWN,
        }
        for d in documents
    ]


def _informative(documents: Sequence[DatasetDocument]) -> tuple[str, ...]:
    """Variables qui varient réellement : une origine toujours vide n'apporte rien."""
    names = ["longueur"]
    if len({d.origin for d in documents}) > 1:
        names.append("origine")
    if len({d.contract_type for d in documents}) > 1:
        names.append("type_contrat")
    return tuple(names)
