import numpy as np

from src.services.face_encoder.base import DetectedFace, FaceEncoder


def make_unit_vector(seed: int, dim: int = 512) -> list[float]:
    """Build a deterministic L2-normalized vector for offline tests."""
    rng = np.random.default_rng(seed)
    vec = rng.normal(size=dim).astype(np.float32)
    norm = float(np.linalg.norm(vec))
    return (vec / norm).tolist()


class FakeEncoder(FaceEncoder):
    """Preset-response encoder used by offline tests."""

    dim: int = 512

    def __init__(self, faces: list[list[DetectedFace]] | None = None) -> None:
        self._queue = list(faces or [])

    def detect(
        self, image_rgb: np.ndarray, det_size: tuple[int, int] = (640, 640)
    ) -> list[DetectedFace]:
        if not self._queue:
            return []
        return list(self._queue.pop(0))
