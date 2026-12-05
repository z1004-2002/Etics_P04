"""Niveau 2 : e5 des clauses, agrégé (moyenne et maximum), régression logistique par document."""

import logging
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

import joblib
import numpy as np
from numpy.typing import NDArray
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedGroupKFold

from etics.application.dto import DocumentScore, TrainingReport, TrainingSample
from etics.application.errors import ConfigurationError
from etics.application.ports.embedder import Embedder
from etics.domain.entities import Clause
from etics.domain.value_objects import LabelDataset

logger = logging.getLogger(__name__)

Matrix = NDArray[np.float64]


class EmbeddingsDocumentClassifier:
    """Entraîné sur l'étiquette de document (dossier) ; graine fixée, pas d'étiquette de clause."""

    model = "e5-logreg"

    def __init__(
        self,
        *,
        embedder: Embedder,
        model_path: Path,
        threshold: float,
        seed: int,
        regularization: float,
        cv_folds: int,
    ) -> None:
        self._embedder = embedder
        self._model_path = model_path
        self._threshold = threshold
        self._seed = seed
        self._regularization = regularization
        self._cv_folds = cv_folds
        self._fitted: LogisticRegression | None = None

    def train(self, samples: Sequence[TrainingSample]) -> TrainingReport:
        features = np.vstack([self._features(sample.clauses) for sample in samples])
        labels = np.array([s.label_dataset is LabelDataset.TOXIC for s in samples], dtype=int)
        groups = np.array([s.group_id or f"document:{s.document_id}" for s in samples])
        folds = self._usable_folds(labels, groups)
        accuracy, f1 = (
            self._cross_validate(features, labels, groups, folds) if folds else (None, None)
        )
        model = self._new_model().fit(features, labels)
        self._model_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, self._model_path)
        self._fitted = model
        return TrainingReport(
            nb_documents=len(samples),
            nb_toxic=int(labels.sum()),
            cv_folds=folds,
            cv_accuracy=accuracy,
            cv_f1_toxic=f1,
            model_path=self._model_path,
        )

    def classify(self, clauses: Sequence[Clause]) -> DocumentScore:
        probability = float(self._model().predict_proba(self._features(clauses))[0, 1])
        return DocumentScore(score=probability, is_toxic=probability >= self._threshold)

    def _model(self) -> LogisticRegression:
        if self._fitted is None:
            if not self._model_path.is_file():
                raise ConfigurationError(
                    f"Modèle introuvable : {self._model_path} (lancer `etics train-classifier`)."
                )
            self._fitted = joblib.load(self._model_path)
        assert self._fitted is not None
        return self._fitted

    def _new_model(self) -> LogisticRegression:
        return LogisticRegression(C=self._regularization, max_iter=1000, random_state=self._seed)

    def _features(self, clauses: Sequence[Clause]) -> Matrix:
        embeddings = np.array(self._embedder.embed_passages([c.text for c in clauses]))
        return np.concatenate([embeddings.mean(axis=0), embeddings.max(axis=0)]).reshape(1, -1)

    def _usable_folds(self, labels: Matrix, groups: NDArray[np.str_]) -> int:
        """Validation croisée seulement si chaque classe a au moins un groupe par pli."""
        groups_per_class = min(
            len({g for g, y in zip(groups, labels, strict=True) if y == cls}) for cls in (0, 1)
        )
        folds = min(self._cv_folds, groups_per_class)
        if folds < self._cv_folds:
            logger.warning(
                "Corpus petit : validation croisée à %d pli(s) au lieu de %d.",
                folds,
                self._cv_folds,
            )
        return folds if folds >= 2 else 0

    def _cross_validate(
        self, features: Matrix, labels: Matrix, groups: NDArray[np.str_], folds: int
    ) -> tuple[float, float]:
        splitter = StratifiedGroupKFold(n_splits=folds, shuffle=True, random_state=self._seed)
        predicted = np.zeros_like(labels)
        for train_idx, test_idx in splitter.split(features, labels, groups):
            model = self._new_model().fit(features[train_idx], labels[train_idx])
            predicted[test_idx] = model.predict(features[test_idx])
        logger.info("Répartition des classes : %s", Counter(labels.tolist()))
        return float(accuracy_score(labels, predicted)), float(f1_score(labels, predicted))
