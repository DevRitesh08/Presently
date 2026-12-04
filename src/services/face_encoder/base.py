from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np


@dataclass
class DetectedFace:
    """Single face detection with bounding box, confidence, embedding, and optional yaw."""

    box: tuple[int, int, int, int]
    score: float
    embedding: list[float]
    yaw: float | None = None


class FaceEncoder(ABC):
    """Interface for face detection and 512-d embedding extraction."""

    dim: int = 512

    @abstractmethod
    def detect(
        self, image_rgb: np.ndarray, det_size: tuple[int, int] = (640, 640)
    ) -> list[DetectedFace]:
        """Detect faces in an RGB image and return L2-normalized embeddings."""
