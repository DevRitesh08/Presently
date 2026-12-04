import numpy as np

from src.services.errors import ServiceError
from src.services.face_encoder.base import DetectedFace, FaceEncoder


class InsightFaceEncoder(FaceEncoder):
    """InsightFace buffalo_l encoder (CPU), lazy-loaded on first detection."""

    dim: int = 512

    def __init__(self) -> None:
        self._app = None
        self._det_size: tuple[int, int] | None = None

    def _ensure_app(self, det_size: tuple[int, int]):
        if self._app is None:
            try:
                from insightface.app import FaceAnalysis
            except ImportError as exc:
                raise ServiceError("Install insightface to enable face enrollment") from exc
            self._app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
        if self._det_size != det_size:
            self._app.prepare(ctx_id=-1, det_size=det_size)
            self._det_size = det_size
        return self._app

    def detect(
        self, image_rgb: np.ndarray, det_size: tuple[int, int] = (640, 640)
    ) -> list[DetectedFace]:
        app = self._ensure_app(det_size)
        image_bgr = image_rgb[:, :, ::-1]
        raw_faces = app.get(image_bgr)
        results = []
        for face in raw_faces:
            vec = np.asarray(face.embedding, dtype=np.float32)
            norm = float(np.linalg.norm(vec))
            if norm > 0:
                vec = vec / norm
            x1, y1, x2, y2 = (int(round(v)) for v in face.bbox[:4])
            pose = getattr(face, "pose", None)
            yaw = float(pose[1]) if pose is not None and len(pose) >= 2 else None
            results.append(
                DetectedFace(
                    box=(x1, y1, x2, y2),
                    score=float(face.det_score),
                    embedding=vec.tolist(),
                    yaw=yaw,
                )
            )
        return results
