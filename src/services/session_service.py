import secrets
from datetime import datetime, timedelta

from src.database import db
from src.services.attendance_service import require_teacher_subject
from src.services.errors import ServiceError
from src.utils.timeutil import now_ist

MIN_SESSION_MINUTES = 1
MAX_SESSION_MINUTES = 60


def open_session(
    teacher_id: int,
    subject_id: int,
    minutes: int = 10,
    now: datetime | None = None,
) -> dict:
    """Open a timed check-in session, closing any previous open session first."""
    require_teacher_subject(teacher_id, subject_id)
    if not (MIN_SESSION_MINUTES <= minutes <= MAX_SESSION_MINUTES):
        raise ServiceError(
            f"Session duration must be between {MIN_SESSION_MINUTES} and "
            f"{MAX_SESSION_MINUTES} minutes"
        )

    current = now or now_ist()
    existing = db.get_open_session_for_subject(subject_id, current)
    if existing:
        db.close_session(existing["session_id"], current)

    closes_at = current + timedelta(minutes=minutes)
    qr_secret = secrets.token_urlsafe(16)
    return db.create_session(subject_id, current.date(), closes_at, qr_secret)


def close_session(teacher_id: int, session_id: int, now: datetime | None = None) -> None:
    """Close an active class session owned by the teacher."""
    sess = db.get_session(session_id)
    if not sess:
        raise ServiceError("Session not found")
    require_teacher_subject(teacher_id, sess["subject_id"])
    db.close_session(session_id, now or now_ist())


def get_live_session(
    teacher_id: int, subject_id: int, now: datetime | None = None
) -> dict | None:
    """Return the currently open session for a teacher's subject, or None."""
    require_teacher_subject(teacher_id, subject_id)
    return db.get_open_session_for_subject(subject_id, now or now_ist())


def list_open_for_student(student_id: int, now: datetime | None = None) -> list[dict]:
    """List open sessions across all subjects the student is enrolled in."""
    return db.get_open_sessions_for_student(student_id, now or now_ist())


def list_checkins(teacher_id: int, session_id: int) -> list[dict]:
    """List students who checked themselves in for this session's date."""
    sess = db.get_session(session_id)
    if not sess:
        raise ServiceError("Session not found")
    require_teacher_subject(teacher_id, sess["subject_id"])

    students = {s["student_id"]: s for s in db.get_enrolled_students(sess["subject_id"])}
    rows = db.get_attendance_for_date(sess["subject_id"], sess["attendance_date"])
    checkins = []
    for row in rows:
        if row.get("method") == "self" and row.get("status") == "present":
            stud = students.get(row["student_id"], {})
            checkins.append(
                {
                    "student_id": row["student_id"],
                    "name": stud.get("name", ""),
                    "roll_no": stud.get("roll_no", ""),
                    "marked_at": row.get("marked_at", ""),
                    "confidence": row.get("confidence"),
                }
            )
    return sorted(checkins, key=lambda r: str(r["marked_at"]), reverse=True)
