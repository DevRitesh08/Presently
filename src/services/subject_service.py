from src.database import db
from src.services.errors import ServiceError
from src.utils.codes import generate_join_code


def create_subject(teacher_id: int, subject_code: str, name: str) -> dict:
    """Validate inputs, generate a unique join code, and create a subject."""
    cleaned_code = subject_code.strip().upper()
    cleaned_name = name.strip()
    if not (2 <= len(cleaned_code) <= 20):
        raise ServiceError("Subject code must be 2 to 20 characters")
    if not (2 <= len(cleaned_name) <= 80):
        raise ServiceError("Subject name must be 2 to 80 characters")

    for _ in range(5):
        join_code = generate_join_code()
        try:
            return db.create_subject(cleaned_code, cleaned_name, join_code, teacher_id)
        except db.DuplicateError:
            continue
    raise ServiceError("Could not generate a unique join code. Please try again.")


def list_teacher_subjects(teacher_id: int) -> list[dict]:
    """Return teacher subjects enriched with student_count and class_count."""
    subjects = db.get_teacher_subjects(teacher_id)
    out = []
    for subj in subjects:
        sid = subj["subject_id"]
        students = db.get_enrolled_students(sid)
        attendance = db.get_subject_attendance(sid)
        dates = {row["attendance_date"] for row in attendance}
        item = subj.copy()
        item["student_count"] = len(students)
        item["class_count"] = len(dates)
        out.append(item)
    return out


def preview_join_code(join_code: str) -> dict:
    """Look up a subject by join code or raise ServiceError."""
    cleaned = join_code.strip().upper()
    if not cleaned:
        raise ServiceError("Enter a join code")
    subj = db.get_subject_by_join_code(cleaned)
    if not subj:
        raise ServiceError("No class found for that code")
    return subj


def join_by_code(student_id: int, join_code: str) -> dict:
    """Enroll a student in the subject matching join_code."""
    subj = preview_join_code(join_code)
    try:
        db.enroll(subj["subject_id"], student_id)
    except db.DuplicateError as exc:
        raise ServiceError("You are already in this class") from exc
    return subj


def leave_subject(student_id: int, subject_id: int) -> None:
    """Unenroll a student from a subject."""
    db.unenroll(subject_id, student_id)


def list_student_subjects(student_id: int) -> list[dict]:
    """Return enrolled subjects with total, attended, pending, and attendance percent."""
    subjects = db.get_student_subjects(student_id)
    logs = db.get_student_attendance(student_id)
    stats: dict[int, dict[str, int]] = {}
    for row in logs:
        sid = row["subject_id"]
        entry = stats.setdefault(sid, {"total": 0, "attended": 0, "pending": 0})
        entry["total"] += 1
        if row.get("status") == "present":
            entry["attended"] += 1
        elif row.get("status") == "pending_review":
            entry["pending"] += 1

    out = []
    for subj in subjects:
        sid = subj["subject_id"]
        entry = stats.get(sid, {"total": 0, "attended": 0, "pending": 0})
        total = entry["total"]
        attended = entry["attended"]
        percent = round(100 * attended / total) if total > 0 else 0
        item = subj.copy()
        item["total"] = total
        item["attended"] = attended
        item["pending"] = entry["pending"]
        item["percent"] = percent
        out.append(item)
    return out


def list_subject_records(teacher_id: int, subject_id: int | None = None) -> list[dict]:
    """Return attendance summary rows grouped by date and subject, newest first."""
    subjects = db.get_teacher_subjects(teacher_id)
    if subject_id is not None:
        subjects = [s for s in subjects if s["subject_id"] == subject_id]
        if not subjects:
            raise ServiceError("Subject not found")

    grouped: dict[tuple[str, int], dict] = {}
    for subj in subjects:
        sid = subj["subject_id"]
        for row in db.get_subject_attendance(sid):
            day = str(row["attendance_date"])
            key = (day, sid)
            bucket = grouped.setdefault(
                key,
                {
                    "attendance_date": day,
                    "subject_name": subj["name"],
                    "present": 0,
                    "total": 0,
                },
            )
            bucket["total"] += 1
            if row.get("status") == "present":
                bucket["present"] += 1

    return sorted(
        grouped.values(),
        key=lambda r: (r["attendance_date"], r["subject_name"]),
        reverse=True,
    )
