
from functools import lru_cache

import joblib

from app.config import BASE_DIR
from app.services.sentiment_service import SentimentService


SENTIMENT_MODEL_PATH = (
    BASE_DIR / "models" / "sentiment_classifier.joblib"
)


class SentimentModelUnavailableError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def get_sentiment_service() -> SentimentService:
    if not SENTIMENT_MODEL_PATH.is_file():
        raise SentimentModelUnavailableError(
            "Sentiment model is not available"
        )

    try:
        model = joblib.load(SENTIMENT_MODEL_PATH)

        return SentimentService(model)

    except Exception as exc:
        raise SentimentModelUnavailableError(
            "Sentiment model could not be loaded"
        ) from exc
