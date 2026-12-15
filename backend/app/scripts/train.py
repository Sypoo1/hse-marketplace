"""Детерминированная учебная выборка. В ней нет данных покупателей."""

from pathlib import Path
from random import Random

from catboost import CatBoostClassifier

from app.core.config import Settings
from app.services.ranking import features

SEED = 42


def synthetic_samples(count: int = 4000) -> tuple[list[list[float]], list[int]]:
    rng = Random(SEED)
    values = []
    labels = []
    for _ in range(count):
        share = rng.choice([0.0, 1.0, rng.random(), rng.random()])
        rating = rng.choice([0.0, rng.uniform(1, 5), rng.uniform(1, 5)])
        viewers = rng.randrange(101)
        row = features(share, rating, viewers)
        # Главный сигнал — история категорий. Остальные помогают при равном интересе.
        chance = 0.025 + 0.74 * row[0] + 0.12 * row[1] + 0.08 * row[2]
        values.append(row)
        labels.append(int(rng.random() < chance))
    return values, labels


def train(path: Path) -> None:
    x, y = synthetic_samples()
    model = CatBoostClassifier(
        iterations=50,
        depth=4,
        random_seed=SEED,
        thread_count=1,
        verbose=False,
        allow_writing_files=False,
    )
    model.fit(x, y)
    model.save_model(str(path))


if __name__ == "__main__":
    train(Settings().model_path)
