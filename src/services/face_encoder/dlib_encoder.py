import numpy as np

from src.services.errors import ServiceError
from src.services.face_encoder.base import DetectedFace, FaceEncoder


class DlibEncoder(FaceEncoder):
    """Optional 128-d dlib encoder (evaluation comparison only)."""

    dim: int = 128

    def detect(
        self, image_rgb: np.ndarray, det_size: tuple[int, int] = (640, 640)
    ) -> list[DetectedFace]:
        try:
            import face_recognition
        except ImportError as exc:
            raise ServiceError("Install face-recognition to enable the dlib encoder") from exc

        locs = face_recognition.face_locations(image_rgb, model="hog")
        if not locs:
            return []
        encodings = face_recognition.face_encodings(image_rgb, known_face_locations=locs)
        results = []
        for (top, right, bottom, left), enc in zip(locs, encodings):
            vec = np.asarray(enc, dtype=np.float32)
            norm = float(np.linalg.norm(vec))
            if norm > 0:
                vec = vec / norm
            results.append(
                DetectedFace(
                    box=(int(left), int(top), int(right), int(bottom)),
                    score=1.0,
                    embedding=vec.tolist(),
                    yaw=None,
                )
            )
        return results
