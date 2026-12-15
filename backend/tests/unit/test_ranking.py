from app.scripts.train import synthetic_samples, train
from app.services.ranking import features, load_model, predict


def test_synthetic_model(tmp_path):
    path = tmp_path / "test.cbm"
    assert synthetic_samples(20) == synthetic_samples(20)
    assert load_model(path) is None
    train(path)
    model = load_model(path)
    assert model is not None
    scores = predict(model, [features(1, 4, 0), features(0, 4, 0)])
    assert scores is not None and scores[0] > scores[1]
    assert features(0, 5, 500) == [0, 1, 1]
    path.write_bytes(b"broken")
    assert load_model(path) is None
