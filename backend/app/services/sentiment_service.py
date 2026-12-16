import logging
import pickle
from pathlib import Path

import joblib
from sklearn.pipeline import FeatureUnion
from sklearn.svm import LinearSVC


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODEL_DIRECTORY = PROJECT_ROOT / "models" / "best_sentiment_model"
MODEL_NAME = "Optimized LinearSVC with word- and character-level TF-IDF"
SENTIMENT_LABELS = {
    0: "negative",
    1: "neutral",
    2: "positive",
}


class SentimentService:
    def __init__(self) -> None:
        self._model: LinearSVC | None = None
        self._vectorizer: FeatureUnion | None = None

    @property
    def is_loaded(self) -> bool:
        return self._model is not None and self._vectorizer is not None

    def load(self) -> None:
        model_path = MODEL_DIRECTORY / "sentiment_model.joblib"
        vectorizer_path = MODEL_DIRECTORY / "tfidf_vectorizer.joblib"

        for artifact_path in (model_path, vectorizer_path):
            if not artifact_path.is_file():
                raise FileNotFoundError(
                    f"Required optimized model artifact was not found: "
                    f"{artifact_path}"
                )

        try:
            model = joblib.load(model_path)
            vectorizer = joblib.load(vectorizer_path)
        except (
            AttributeError,
            EOFError,
            ImportError,
            OSError,
            pickle.UnpicklingError,
            TypeError,
            ValueError,
        ) as exc:
            raise RuntimeError(
                "Could not load the optimized sentiment model artifacts. "
                "Check that the files are compatible with the installed "
                "scikit-learn and joblib versions."
            ) from exc

        if not isinstance(model, LinearSVC):
            raise RuntimeError(
                "The optimized sentiment classifier must be a LinearSVC; "
                f"found {type(model).__name__}."
            )
        if not isinstance(vectorizer, FeatureUnion):
            raise RuntimeError(
                "The optimized TF-IDF vectorizer must be a FeatureUnion; "
                f"found {type(vectorizer).__name__}."
            )

        class_ids = tuple(int(class_id) for class_id in model.classes_)
        if class_ids != tuple(SENTIMENT_LABELS):
            raise RuntimeError(
                "Unexpected optimized model class ordering. Expected "
                f"{tuple(SENTIMENT_LABELS)}, found {class_ids}."
            )

        self._model = model
        self._vectorizer = vectorizer
        logger.info("Loaded optimized sentiment model from %s", MODEL_DIRECTORY)

    def predict(self, text: str) -> tuple[int, str]:
        if not self.is_loaded or self._model is None or self._vectorizer is None:
            raise RuntimeError("The sentiment model has not been loaded.")

        transformed_text = self._vectorizer.transform([text])
        predicted_class = int(self._model.predict(transformed_text)[0])
        return predicted_class, SENTIMENT_LABELS[predicted_class]
