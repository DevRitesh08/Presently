from datetime import date, datetime, timezone

from src.database.config import get_supabase


class DuplicateError(Exception):
    """Raised when a unique constraint is violated."""


def _iso_date(value: date | str) -> str:
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def _raise_if_duplicate(exc: Exception) -> None:
    if getattr(exc, "code", None) == "23505":
        raise DuplicateError(str(exc)) from exc
    raise exc


def create_teacher(username: str, password_hash: str, name: str) -> dict:
    """Insert and return a teacher record."""
    try:
        res = (
            get_supabase()
            .table("teachers")
            .insert({"username": username, "password_hash": password_hash, "name": name})
            .execute()
        )
        return res.data[0]
    except Exception as exc:
        _raise_if_duplicate(exc)


def get_teacher_by_username(username: str) -> dict | None:
    """Fetch a teacher record by username, or None."""
    rows = (
        get_supabase()
        .table("teachers")
        .select("*")
        .eq("username", username)
        .limit(1)
        .execute()
        .data
    )
    return rows[0] if rows else None


def create_student(roll_no: str, name: str, password_hash: str) -> dict:
    """Insert and return a student record."""
    try:
        res = (
            get_supabase()
            .table("students")
            .insert({"roll_no": roll_no, "name": name, "password_hash": password_hash})
            .execute()
        )
        return res.data[0]
    except Exception as exc:
        _raise_if_duplicate(exc)


def get_student(student_id: int) -> dict | None:
    """Fetch a student record by ID, or None."""
    rows = (
        get_supabase()
        .table("students")
        .select("student_id, roll_no, name, consent_at")
        .eq("student_id", student_id)
        .limit(1)
        .execute()
        .data
    )
    return rows[0] if rows else None


def get_student_by_roll_no(roll_no: str) -> dict | None:
    """Fetch a student record (including password_hash for login) by roll number, or None."""
    rows = (
        get_supabase()
        .table("students")
        .select("student_id, roll_no, name, password_hash, consent_at")
        .eq("roll_no", roll_no)
        .limit(1)
        .execute()
        .data
    )
    return rows[0] if rows else None


def create_subject(
    subject_code: str, name: str, join_code: str, teacher_id: int
) -> dict:
    """Insert and return a subject record."""
    try:
        res = (
            get_supabase()
            .table("subjects")
            .insert(
                {
                    "subject_code": subject_code,
                    "name": name,
                    "join_code": join_code,
                    "teacher_id": teacher_id,
                }
            )
            .execute()
        )
        return res.data[0]
    except Exception as exc:
        _raise_if_duplicate(exc)


def get_subject_by_join_code(join_code: str) -> dict | None:
    """Fetch a subject record by join code, or None."""
    rows = (
        get_supabase()
        .table("subjects")
        .select("*")
        .eq("join_code", join_code)
        .limit(1)
        .execute()
        .data
    )
    return rows[0] if rows else None


def get_teacher_subjects(teacher_id: int) -> list[dict]:
    """List all subjects owned by a teacher."""
    return (
        get_supabase()
        .table("subjects")
        .select("*")
        .eq("teacher_id", teacher_id)
        .order("subject_id")
        .execute()
        .data
    )


def enroll(subject_id: int, student_id: int) -> None:
    """Enroll a student in a subject; raise DuplicateError if already enrolled."""
    try:
        (
            get_supabase()
            .table("enrollments")
            .insert({"subject_id": subject_id, "student_id": student_id})
            .execute()
        )
    except Exception as exc:
        _raise_if_duplicate(exc)


def unenroll(subject_id: int, student_id: int) -> None:
    """Remove a student enrollment from a subject."""
    (
        get_supabase()
        .table("enrollments")
        .delete()
        .eq("subject_id", subject_id)
        .eq("student_id", student_id)
        .execute()
    )


def get_student_subjects(student_id: int) -> list[dict]:
    """List all subjects a student is enrolled in."""
    rows = (
        get_supabase()
        .table("enrollments")
        .select("subjects(*)")
        .eq("student_id", student_id)
        .execute()
        .data
    )
    return [row["subjects"] for row in rows if row.get("subjects")]


def get_enrolled_students(subject_id: int) -> list[dict]:
    """List all students enrolled in a subject."""
    rows = (
        get_supabase()
        .table("enrollments")
        .select("students(student_id, roll_no, name, consent_at)")
        .eq("subject_id", subject_id)
        .execute()
        .data
    )
    return [row["students"] for row in rows if row.get("students")]


def upsert_attendance(rows: list[dict]) -> None:
    """Insert or update attendance rows keyed by (subject_id, student_id, attendance_date)."""
    if not rows:
        return
    now_iso = datetime.now(timezone.utc).isoformat()
    payload = [
        {
            "subject_id": item["subject_id"],
            "student_id": item["student_id"],
            "attendance_date": _iso_date(item["attendance_date"]),
            "status": item["status"],
            "confidence": item.get("confidence"),
            "marked_at": now_iso,
        }
        for item in rows
    ]
    (
        get_supabase()
        .table("attendance_logs")
        .upsert(payload, on_conflict="subject_id,student_id,attendance_date")
        .execute()
    )


def get_subject_attendance(subject_id: int) -> list[dict]:
    """List all attendance rows for a subject."""
    return (
        get_supabase()
        .table("attendance_logs")
        .select("*")
        .eq("subject_id", subject_id)
        .execute()
        .data
    )


def get_student_attendance(student_id: int) -> list[dict]:
    """List all attendance rows for a student."""
    return (
        get_supabase()
        .table("attendance_logs")
        .select("*")
        .eq("student_id", student_id)
        .execute()
        .data
    )
