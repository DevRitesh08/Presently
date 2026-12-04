import csv
import io
from datetime import date

from src.database import db
from src.services.attendance_service import require_teacher_subject


def list_subject_dates(teacher_id: int, subject_id: int) -> list[date]:
    """Return unique attendance dates for a teacher's subject, newest first."""
    require_teacher_subject(teacher_id, subject_id)
    rows = db.get_subject_attendance(subject_id)
    dates = {date.fromisoformat(str(row["attendance_date"])[:10]) for row in rows}
    return sorted(dates, reverse=True)


def date_detail(teacher_id: int, subject_id: int, attendance_date: date) -> list[dict]:
    """Return per-student attendance details for one subject and date."""
    require_teacher_subject(teacher_id, subject_id)
    students = {s["student_id"]: s for s in db.get_enrolled_students(subject_id)}
    logs = {
        row["student_id"]: row
        for row in db.get_attendance_for_date(subject_id, attendance_date)
    }

    out = []
    for sid, stud in sorted(students.items(), key=lambda item: item[1]["roll_no"]):
        log = logs.get(sid)
        out.append(
            {
                "roll_no": stud["roll_no"],
                "name": stud["name"],
                "status": log["status"] if log else "absent",
                "confidence": log.get("confidence") if log else None,
                "method": log.get("method", "manual") if log else "manual",
            }
        )
    return out


def to_csv(rows: list[dict]) -> str:
    """Serialize per-student attendance rows to CSV without IDs or embeddings."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Roll no", "Name", "Status", "Confidence", "Method"])
    for row in rows:
        conf = "" if row.get("confidence") is None else f"{row['confidence']:.2f}"
        writer.writerow(
            [row["roll_no"], row["name"], row["status"], conf, row.get("method", "")]
        )
    return buf.getvalue()
