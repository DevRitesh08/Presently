import cv2
import numpy as np

from src.services.errors import ServiceError
from src.services.face_encoder.base import DetectedFace

MIN_DET_SCORE = 0.60
MIN_FACE_SIDE = 80
MIN_SHARPNESS = 12.0
_SHARPNESS_SIDE = 160
MIN_PHOTO_AGREEMENT = 0.50
DUPLICATE_THRESHOLD = 0.65
MIN_PHOTOS = 3
MAX_PHOTOS = 5


def cosine(a: list[float] | np.ndarray, b: list[float] | np.ndarray) -> float:
    """Compute cosine similarity between two embeddings."""
    va = np.asarray(a, dtype=np.float32)
    vb = np.asarray(b, dtype=np.float32)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0.0:
        return 0.0
    return float(np.dot(va, vb) / denom)


def normalize(vec: list[float] | np.ndarray) -> list[float]:
    """L2-normalize a vector to unit length."""
    arr = np.asarray(vec, dtype=np.float32)
    norm = float(np.linalg.norm(arr))
    if norm == 0.0:
        raise ValueError("Cannot normalize zero vector")
    return (arr / norm).tolist()


def mean_embedding(vectors: list[list[float]]) -> list[float]:
    """Average a non-empty list of embeddings and L2-normalize the result."""
    if not vectors:
        raise ValueError("Cannot average empty vector list")
    stacked = np.asarray(vectors, dtype=np.float32)
    return normalize(stacked.mean(axis=0))


def sharpness(image_rgb: np.ndarray, box: tuple[int, int, int, int]) -> float:
    """Measure face crop sharpness on a fixed 160x160 scale using Laplacian variance."""
    h, w = image_rgb.shape[:2]
    x1, y1, x2, y2 = box
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(w, x2), min(h, y2)
    if x2 <= x1 or y2 <= y1:
        return 0.0
    crop = image_rgb[y1:y2, x1:x2]
    normalized = cv2.resize(crop, (_SHARPNESS_SIDE, _SHARPNESS_SIDE), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(normalized, cv2.COLOR_RGB2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def check_photo(image_rgb: np.ndarray, faces: list[DetectedFace]) -> DetectedFace:
    """Validate that an enrollment photo contains one sharp, clear face."""
    if not faces:
        raise ServiceError("No face detected. Face the camera in good light.")
    if len(faces) > 1:
        raise ServiceError("Multiple faces detected. Only one person should be in frame.")

    face = faces[0]
    if face.score < MIN_DET_SCORE:
        raise ServiceError("Face detection confidence is low. Hold still in good light.")

    x1, y1, x2, y2 = face.box
    if min(x2 - x1, y2 - y1) < MIN_FACE_SIDE:
        raise ServiceError("Face is too small. Move closer to the camera.")

    score = sharpness(image_rgb, face.box)
    if score < MIN_SHARPNESS:
        raise ServiceError(
            f"Photo is too blurry (sharpness {score:.0f}, minimum {MIN_SHARPNESS:.0f}). "
            "Hold still and try again."
        )

    return face
