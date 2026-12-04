from functools import lru_cache

from src.services.errors import ServiceError
from src.services.face_encoder.base import DetectedFace, FaceEncoder
from src.services.face_encoder.fake_encoder import FakeEncoder
from src.services.face_encoder.insightface_encoder import InsightFaceEncoder
from src.utils import config

__all__ = ["DetectedFace", "FaceEncoder", "FakeEncoder", "InsightFaceEncoder", "get_encoder"]


@lru_cache(maxsize=1)
def get_encoder() -> FaceEncoder:
    """Return one shared face encoder instance for the current process."""
    backend = config.ENCODER_BACKEND
    if backend == "insightface":
        return InsightFaceEncoder()
    if backend == "fake":
        return FakeEncoder()
    raise ServiceError(f"Unsupported encoder backend: {backend}")
