from src.database import db
from src.services.errors import ServiceError


def list_pending(teacher_id: int) -> list[dict]:
    """Return pending_review attendance rows for a teacher's subjects."""
    return db.get_pending_reviews(teacher_id)


def pending_count(teacher_id: int) -> int:
    """Return the count of pending_review rows waiting for a teacher."""
    return db.count_pending_reviews(teacher_id)


def resolve(teacher_id: int, log_id: int, approve: bool) -> None:
    """Approve or reject a pending attendance row after verifying ownership."""
    log = db.get_attendance_log(log_id)
    subj = log.get("subjects") if log else None
    if not subj or subj.get("teacher_id") != teacher_id:
        raise ServiceError("Review item not found")
    db.resolve_attendance(log_id, "present" if approve else "absent")
