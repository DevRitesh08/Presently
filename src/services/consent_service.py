from src.database import db
from src.utils.timeutil import now_ist


def has_consent(student: dict | None) -> bool:
    """Return True if the student has a recorded consent timestamp."""
    return bool(student and student.get("consent_at"))


def grant_consent(student_id: int) -> dict:
    """Record consent timestamp in IST and return the updated student dict."""
    db.set_consent(student_id, now_ist())
    updated = db.get_student(student_id)
    if not updated:
        return {"student_id": student_id, "consent_at": now_ist().isoformat()}
    return updated


def delete_face_data(student_id: int) -> None:
    """Withdraw consent and erase the student's stored face template."""
    db.clear_face_data(student_id)
