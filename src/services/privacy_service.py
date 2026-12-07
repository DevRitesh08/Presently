from src.database import db
from src.services.auth_service import verify_password
from src.services.errors import ServiceError


def export_my_data(student_id: int) -> dict:
    """Export a student's profile, enrollments, and attendance without secrets or vectors."""
    student = db.get_student(student_id)
    if not student:
        raise ServiceError("Student not found")

    has_face = db.get_face_embedding(student_id) is not None
    subjects = db.get_student_subjects(student_id)
    logs = db.get_student_attendance(student_id)
    subj_names = {s["subject_id"]: s["name"] for s in subjects}

    return {
        "roll_no": student["roll_no"],
        "name": student["name"],
        "consent_at": student.get("consent_at"),
        "face_enrolled": has_face,
        "subjects": [
            {"subject_code": s["subject_code"], "name": s["name"]}
            for s in subjects
        ],
        "attendance": [
            {
                "subject": subj_names.get(r["subject_id"], str(r["subject_id"])),
                "date": str(r["attendance_date"]),
                "status": r["status"],
                "method": r.get("method", "face"),
            }
            for r in sorted(logs, key=lambda row: str(row["attendance_date"]), reverse=True)
        ],
    }


def delete_account(student_id: int, password: str) -> None:
    """Verify the student's password and permanently delete their account."""
    student = db.get_student_with_password(student_id)
    if not student:
        raise ServiceError("Student not found")

    stored_hash = student.get("password_hash") or ""
    try:
        ok = bool(stored_hash) and verify_password(password, stored_hash)
    except ServiceError:
        ok = False
    if not ok:
        raise ServiceError("Incorrect password")

    db.delete_student(student_id)
