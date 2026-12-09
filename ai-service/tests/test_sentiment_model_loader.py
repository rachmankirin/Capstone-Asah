
from unittest.mock import Mock

import pytest

from app.services import sentiment_model_loader as loader
from app.services.sentiment_service import SentimentService


@pytest.fixture(autouse=True)
def clear_model_cache():
    loader.get_sentiment_service.cache_clear()
    yield
    loader.get_sentiment_service.cache_clear()


@pytest.fixture
def model_path(tmp_path, monkeypatch):
    path = tmp_path / "sentiment_classifier.joblib"

    monkeypatch.setattr(
        loader,
        "SENTIMENT_MODEL_PATH",
        path,
    )

    return path


@pytest.fixture
def mock_model():
    model = Mock()
    model.classes_ = ["negatif", "positif"]
    model.predict.return_value = ["positif"]
    model.predict_proba.return_value = [[0.03, 0.97]]

    return model


def test_load_and_cache_model(
    model_path, mock_model, monkeypatch
):
    model_path.touch()

    mock_load = Mock(return_value=mock_model)

    monkeypatch.setattr(
        loader.joblib,
        "load",
        mock_load,
    )

    first = loader.get_sentiment_service()
    second = loader.get_sentiment_service()

    assert isinstance(first, SentimentService)
    assert first is second

    mock_load.assert_called_once_with(model_path)


def test_missing_model_file(model_path, monkeypatch):
    mock_load = Mock()

    monkeypatch.setattr(
        loader.joblib,
        "load",
        mock_load,
    )

    with pytest.raises(
        loader.SentimentModelUnavailableError
    ):
        loader.get_sentiment_service()

    mock_load.assert_not_called()


def test_corrupted_model_file(
    model_path, monkeypatch
):
    model_path.touch()

    monkeypatch.setattr(
        loader.joblib,
        "load",
        Mock(side_effect=ValueError("Corrupted model")),
    )

    with pytest.raises(
        loader.SentimentModelUnavailableError
    ):
        loader.get_sentiment_service()


def test_incompatible_model(
    model_path, mock_model, monkeypatch
):
    model_path.touch()
    mock_model.classes_ = ["positif", "netral"]

    monkeypatch.setattr(
        loader.joblib,
        "load",
        Mock(return_value=mock_model),
    )

    with pytest.raises(
        loader.SentimentModelUnavailableError
    ):
        loader.get_sentiment_service()


def test_retry_when_model_becomes_available(
    model_path, mock_model, monkeypatch
):
    with pytest.raises(
        loader.SentimentModelUnavailableError
    ):
        loader.get_sentiment_service()

    model_path.touch()

    monkeypatch.setattr(
        loader.joblib,
        "load",
        Mock(return_value=mock_model),
    )

    service = loader.get_sentiment_service()

    result = service.analyze("Ayamnya enak")

    assert result.label == "positif"
    assert result.confidence == pytest.approx(0.97)


def test_real_joblib_pipeline(model_path):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline

    texts = [
        "ayam enak",
        "pelayanan ramah",
        "ayam dingin",
        "pelayanan buruk",
    ]

    labels = [
        "positif",
        "positif",
        "negatif",
        "negatif",
    ]

    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer()),
        (
            "classifier",
            LogisticRegression(random_state=42),
        ),
    ])

    pipeline.fit(texts, labels)

    loader.joblib.dump(pipeline, model_path)

    service = loader.get_sentiment_service()

    for text in texts:
        expected_label = str(
            pipeline.predict([text])[0]
        )

        class_index = list(
            pipeline.classes_
        ).index(expected_label)

        expected_confidence = float(
            pipeline.predict_proba([text])[0][class_index]
        )

        result = service.analyze(text)

        assert result.label == expected_label
        assert result.confidence == pytest.approx(
            expected_confidence
        )

    assert loader.get_sentiment_service() is service
