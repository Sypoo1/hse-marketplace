"""Единый порядок и диапазон признаков для обучения и выдачи."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from catboost import CatBoostClassifier

log = logging.getLogger(__name__)


def features(share: float, rating: float, viewers: int) -> list[float]:
    return [share, rating / 5, min(viewers, 100) / 100]


def load_model(path: Path) -> CatBoostClassifier | None:
    if not path.is_file():
        log.warning("Нет файла CatBoost, используем популярные товары")
        return None
    from catboost import CatBoostClassifier, CatBoostError

    model = CatBoostClassifier()
    try:
        model.load_model(str(path))
    except (CatBoostError, OSError):
        log.warning("Модель недоступна, используем популярные товары")
        return None
    if len(model.feature_names_) != 3 or list(model.classes_) != [0, 1]:
        log.warning("Неверные признаки или классы CatBoost, используем популярные товары")
        return None
    logging.getLogger("uvicorn.error.market").info(
        "CatBoost loaded trees=%d", model.tree_count_
    )
    return model


def predict(model: CatBoostClassifier, rows: list[list[float]]) -> list[float] | None:
    from catboost import CatBoostError

    try:
        result = model.predict_proba(rows, thread_count=1)
        return [float(score[1]) for score in result]
    except CatBoostError:
        log.warning("Ошибка оценки товаров, используем популярные")
        return None
