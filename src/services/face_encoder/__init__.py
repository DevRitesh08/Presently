from functools import lru_cache

from src.services.errors import ServiceError
from src.services.face_encoder.base import DetectedFace, FaceEncoder
from src.services.face_encoder.dlib_encoder import DlibEncoder
from src.services.face_encoder.fake_encoder import FakeEncoder
from src.services.face_encoder.insightface_encoder import InsightFaceEncoder
from src.utils import config

__all__ = [
    "DetectedFace",
    "DlibEncoder",
    "FaceEncoder",
    "FakeEncoder",
    "InsightFaceEncoder",
    "get_encoder",
    "get_encoder_by_name",
]


@lru_cache(maxsize=4)
def get_encoder_by_name(backend: str) -> FaceEncoder:
    """Return one shared face encoder instance for a named backend."""
    key = backend.strip().lower()
    if key == "insightface":
        return InsightFaceEncoder()
    if key == "dlib":
        return DlibEncoder()
    if key == "fake":
        return FakeEncoder()
    raise ServiceError(f"Unsupported encoder backend: {backend}")


def get_encoder() -> FaceEncoder:
    """Return the configured face encoder instance."""
    return get_encoder_by_name(config.ENCODER_BACKEND)
