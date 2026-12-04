import numpy as np

from src.database import db
from src.services.consent_service import has_consent
from src.services.errors import ServiceError
from src.services.face_encoder import get_encoder
from src.services.face_quality import (
    DUPLICATE_THRESHOLD,
    MAX_PHOTOS,
    MIN_PHOTO_AGREEMENT,
    MIN_PHOTOS,
    check_photo,
    cosine,
    mean_embedding,
)


def check_enrollment_photo(student_id: int, image_rgb: np.ndarray) -> list[float]:
    """Validate consent and photo quality, then return a single 512-d unit vector."""
    student = db.get_student(student_id)
    if not has_consent(student):
        raise ServiceError("Please give consent first")
    faces = get_encoder().detect(image_rgb)
    face = check_photo(image_rgb, faces)
    return face.embedding


def enroll_face(student_id: int, embeddings: list[list[float]]) -> dict:
    """Average 3 to 5 consistent photos, check duplicates, and save the profile."""
    student = db.get_student(student_id)
    if not has_consent(student):
        raise ServiceError("Please give consent first")
    if len(embeddings) < MIN_PHOTOS or len(embeddings) > MAX_PHOTOS:
        raise ServiceError(f"Capture between {MIN_PHOTOS} and {MAX_PHOTOS} photos first")

    for idx, vec in enumerate(embeddings):
        others = [v for j, v in enumerate(embeddings) if j != idx]
        others_mean = mean_embedding(others)
        if cosine(vec, others_mean) < MIN_PHOTO_AGREEMENT:
            raise ServiceError(
                f"Photo {idx + 1} did not match the others. Retake it or start over."
            )

    averaged = mean_embedding(embeddings)
    for row in db.get_all_face_embeddings(exclude_student_id=student_id):
        if cosine(averaged, row["face_embedding"]) >= DUPLICATE_THRESHOLD:
            raise ServiceError("This face is already enrolled under another account")

    db.set_face_embedding(student_id, averaged)
    return {"enrolled": True, "photos_used": len(embeddings)}


def get_enrollment_status(student_id: int) -> dict:
    """Return whether the student has an enrolled face and consent timestamp."""
    student = db.get_student(student_id)
    vec = db.get_face_embedding(student_id)
    return {
        "enrolled": vec is not None,
        "consent_at": student.get("consent_at") if student else None,
        "enrolled_at": None,
    }


def count_subject_faces(subject_id: int) -> tuple[int, int]:
    """Return (enrolled_faces, total_students) for a subject."""
    enrolled = len(db.get_subject_face_embeddings(subject_id))
    total = len(db.get_enrolled_students(subject_id))
    return enrolled, total
