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
    """Insert and return a student record without face_embedding."""
    try:
        res = (
            get_supabase()
            .table("students")
            .insert({"roll_no": roll_no, "name": name, "password_hash": password_hash})
            .execute()
        )
        row = res.data[0]
        return {k: v for k, v in row.items() if k != "face_embedding"}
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


def get_student_with_password(student_id: int) -> dict | None:
    """Fetch a student record including password_hash for re-authentication checks."""
    rows = (
        get_supabase()
        .table("students")
        .select("student_id, roll_no, name, password_hash, consent_at")
        .eq("student_id", student_id)
        .limit(1)
        .execute()
        .data
    )
    return rows[0] if rows else None


def delete_student(student_id: int) -> None:
    """Delete a student record (enrollments and attendance cascade in Postgres)."""
    get_supabase().table("students").delete().eq("student_id", student_id).execute()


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
            "method": item.get("method", "face"),
            "liveness_passed": item.get("liveness_passed"),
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


def parse_pgvector(value) -> list[float] | None:
    """Convert a pgvector list or '[0.1,0.2,...]' string into floats."""
    if value is None:
        return None
    if isinstance(value, str):
        body = value.strip().strip("[]")
        return [float(x) for x in body.split(",")] if body else None
    return [float(x) for x in value]


def set_consent(student_id: int, consent_at) -> None:
    """Store the student's consent timestamp."""
    ts = consent_at.isoformat() if isinstance(consent_at, datetime) else str(consent_at)
    (
        get_supabase()
        .table("students")
        .update({"consent_at": ts})
        .eq("student_id", student_id)
        .execute()
    )


def set_face_embedding(student_id: int, embedding: list[float] | None) -> None:
    """Store or clear a student's 512-d face embedding."""
    if embedding is not None:
        if len(embedding) != 512:
            raise ValueError("face_embedding must have length 512")
        payload = "[" + ",".join(str(float(x)) for x in embedding) + "]"
    else:
        payload = None
    (
        get_supabase()
        .table("students")
        .update({"face_embedding": payload})
        .eq("student_id", student_id)
        .execute()
    )


def get_face_embedding(student_id: int) -> list[float] | None:
    """Fetch and parse a student's stored face embedding, or None."""
    rows = (
        get_supabase()
        .table("students")
        .select("face_embedding")
        .eq("student_id", student_id)
        .limit(1)
        .execute()
        .data
    )
    if not rows:
        return None
    return parse_pgvector(rows[0].get("face_embedding"))


def get_all_face_embeddings(exclude_student_id: int | None = None) -> list[dict]:
    """Return {student_id, face_embedding} for enrolled faces, optionally excluding one."""
    query = (
        get_supabase()
        .table("students")
        .select("student_id, face_embedding")
        .not_.is_("face_embedding", "null")
    )
    if exclude_student_id is not None:
        query = query.neq("student_id", exclude_student_id)
    rows = query.execute().data
    return [
        {
            "student_id": row["student_id"],
            "face_embedding": parse_pgvector(row["face_embedding"]),
        }
        for row in rows
        if row.get("face_embedding") is not None
    ]


def get_subject_face_embeddings(subject_id: int) -> list[dict]:
    """Return {student_id, face_embedding} for students enrolled in a subject."""
    rows = (
        get_supabase()
        .table("enrollments")
        .select("students(student_id, face_embedding)")
        .eq("subject_id", subject_id)
        .execute()
        .data
    )
    out = []
    for row in rows:
        student = row.get("students")
        if student and student.get("face_embedding") is not None:
            out.append(
                {
                    "student_id": student["student_id"],
                    "face_embedding": parse_pgvector(student["face_embedding"]),
                }
            )
    return out


def clear_face_data(student_id: int) -> None:
    """Clear both face_embedding and consent_at for a student."""
    (
        get_supabase()
        .table("students")
        .update({"face_embedding": None, "consent_at": None})
        .eq("student_id", student_id)
        .execute()
    )


def get_attendance_for_date(subject_id: int, attendance_date: date | str) -> list[dict]:
    """List attendance rows for one subject on a given date."""
    return (
        get_supabase()
        .table("attendance_logs")
        .select("*")
        .eq("subject_id", subject_id)
        .eq("attendance_date", _iso_date(attendance_date))
        .execute()
        .data
    )


def get_pending_reviews(teacher_id: int) -> list[dict]:
    """List pending_review attendance rows for a teacher's subjects, oldest first."""
    rows = (
        get_supabase()
        .table("attendance_logs")
        .select(
            "id, subject_id, student_id, attendance_date, confidence, "
            "subjects!inner(name, teacher_id), students(name, roll_no)"
        )
        .eq("status", "pending_review")
        .eq("subjects.teacher_id", teacher_id)
        .order("attendance_date")
        .execute()
        .data
    )
    out = []
    for row in rows:
        subj = row.get("subjects") or {}
        stud = row.get("students") or {}
        out.append(
            {
                "id": row["id"],
                "subject_id": row["subject_id"],
                "subject_name": subj.get("name", ""),
                "student_id": row["student_id"],
                "student_name": stud.get("name", ""),
                "roll_no": stud.get("roll_no", ""),
                "attendance_date": row["attendance_date"],
                "confidence": row.get("confidence"),
            }
        )
    return out


def get_attendance_log(log_id: int) -> dict | None:
    """Fetch an attendance row with its subject owner for authorization checks."""
    rows = (
        get_supabase()
        .table("attendance_logs")
        .select("id, subject_id, subjects(teacher_id)")
        .eq("id", log_id)
        .limit(1)
        .execute()
        .data
    )
    return rows[0] if rows else None


def resolve_attendance(log_id: int, status: str) -> None:
    """Resolve a pending attendance row as present or absent with method='manual'."""
    if status not in ("present", "absent"):
        raise ValueError("Resolved status must be 'present' or 'absent'")
    now_iso = datetime.now(timezone.utc).isoformat()
    (
        get_supabase()
        .table("attendance_logs")
        .update({"status": status, "method": "manual", "marked_at": now_iso})
        .eq("id", log_id)
        .execute()
    )


def count_pending_reviews(teacher_id: int) -> int:
    """Count pending_review rows across all subjects owned by a teacher."""
    res = (
        get_supabase()
        .table("attendance_logs")
        .select("id, subjects!inner(teacher_id)", count="exact")
        .eq("status", "pending_review")
        .eq("subjects.teacher_id", teacher_id)
        .execute()
    )
    return res.count or 0


def create_session(
    subject_id: int, attendance_date: date | str, closes_at: datetime, qr_secret: str
) -> dict:
    """Insert and return a timed class session."""
    res = (
        get_supabase()
        .table("class_sessions")
        .insert(
            {
                "subject_id": subject_id,
                "attendance_date": _iso_date(attendance_date),
                "closes_at": closes_at.isoformat(),
                "closed_early": False,
                "qr_secret": qr_secret,
            }
        )
        .execute()
    )
    return res.data[0]


def get_session(session_id: int) -> dict | None:
    """Fetch a class session by ID, or None."""
    rows = (
        get_supabase()
        .table("class_sessions")
        .select("*")
        .eq("session_id", session_id)
        .limit(1)
        .execute()
        .data
    )
    return rows[0] if rows else None


def get_open_session_for_subject(subject_id: int, now: datetime) -> dict | None:
    """Return the active open session for a subject, or None."""
    rows = (
        get_supabase()
        .table("class_sessions")
        .select("*")
        .eq("subject_id", subject_id)
        .eq("closed_early", False)
        .gt("closes_at", now.isoformat())
        .order("session_id", desc=True)
        .limit(1)
        .execute()
        .data
    )
    return rows[0] if rows else None


def close_session(session_id: int, now: datetime) -> None:
    """Mark a class session closed immediately."""
    (
        get_supabase()
        .table("class_sessions")
        .update({"closed_early": True, "closes_at": now.isoformat()})
        .eq("session_id", session_id)
        .execute()
    )


def get_open_sessions_for_student(student_id: int, now: datetime) -> list[dict]:
    """List open class sessions for subjects a student is enrolled in."""
    subjects = get_student_subjects(student_id)
    if not subjects:
        return []
    subj_map = {s["subject_id"]: s for s in subjects}
    rows = (
        get_supabase()
        .table("class_sessions")
        .select("*")
        .in_("subject_id", list(subj_map.keys()))
        .eq("closed_early", False)
        .gt("closes_at", now.isoformat())
        .order("session_id", desc=True)
        .execute()
        .data
    )
    out = []
    for row in rows:
        subj = subj_map.get(row["subject_id"], {})
        item = row.copy()
        item["subject_name"] = subj.get("name", "")
        item["subject_code"] = subj.get("subject_code", "")
        out.append(item)
    return out
