import csv
import io
import math

from src.database import db
from src.services.attendance_service import require_teacher_subject
from src.utils import config

WATCH_BAND = 5.0


def classes_needed(attended: int, total: int, percent: float = 75) -> int:
    """Return minimum consecutive classes to reach the target attendance percent."""
    if total <= 0 or percent <= 0:
        return 0
    if percent == 75:
        return max(0, 3 * total - 4 * attended)
    p = percent / 100.0
    if p >= 1.0:
        return max(0, total - attended)
    if (attended / total) >= p:
        return 0
    return max(0, math.ceil((p * total - attended) / (1.0 - p) - 1e-12))


def status_for(percent: float, limit: float = 75) -> str:
    """Classify attendance percent as OK, Watch, or Shortage."""
    if percent < limit:
        return "Shortage"
    if percent < limit + WATCH_BAND:
        return "Watch"
    return "OK"


def subject_shortage(
    teacher_id: int, subject_id: int, limit: float | None = None
) -> list[dict]:
    """Compute per-student shortage status for a teacher's subject, worst first."""
    require_teacher_subject(teacher_id, subject_id)
    target = config.SHORTAGE_PERCENT if limit is None else float(limit)
    students = db.get_enrolled_students(subject_id)
    logs = db.get_subject_attendance(subject_id)

    counts: dict[int, dict[str, int]] = {}
    for row in logs:
        sid = row["student_id"]
        entry = counts.setdefault(sid, {"attended": 0, "total": 0})
        entry["total"] += 1
        if row.get("status") == "present":
            entry["attended"] += 1

    rows = []
    for stud in students:
        sid = stud["student_id"]
        entry = counts.get(sid, {"attended": 0, "total": 0})
        attended = entry["attended"]
        total = entry["total"]
        if total == 0:
            pct = 0.0
            status = "OK"
            needed = 0
        else:
            pct = round(100.0 * attended / total, 1)
            status = status_for(pct, target)
            needed = classes_needed(attended, total, target)
        rows.append(
            {
                "student_id": sid,
                "name": stud["name"],
                "roll_no": stud["roll_no"],
                "attended": attended,
                "total": total,
                "percent": pct,
                "status": status,
                "needed": needed,
            }
        )

    order = {"Shortage": 0, "Watch": 1, "OK": 2}
    return sorted(rows, key=lambda r: (order[r["status"]], r["percent"], r["roll_no"]))


def student_notices(student_id: int, limit: float | None = None) -> dict[int, dict]:
    """Return Shortage/Watch notices keyed by subject_id for one student."""
    target = config.SHORTAGE_PERCENT if limit is None else float(limit)
    subjects = db.get_student_subjects(student_id)
    logs = db.get_student_attendance(student_id)

    counts: dict[int, dict[str, int]] = {}
    for row in logs:
        sid = row["subject_id"]
        entry = counts.setdefault(sid, {"attended": 0, "total": 0})
        entry["total"] += 1
        if row.get("status") == "present":
            entry["attended"] += 1

    notices: dict[int, dict] = {}
    for subj in subjects:
        sid = subj["subject_id"]
        entry = counts.get(sid, {"attended": 0, "total": 0})
        total = entry["total"]
        if total == 0:
            continue
        attended = entry["attended"]
        pct = round(100.0 * attended / total, 1)
        status = status_for(pct, target)
        if status in ("Shortage", "Watch"):
            notices[sid] = {
                "status": status,
                "percent": pct,
                "needed": classes_needed(attended, total, target),
                "limit": int(target),
            }
    return notices


def to_csv(rows: list[dict]) -> str:
    """Export shortage report rows as CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Roll no", "Name", "Attended", "Total", "Percent", "Status", "Classes needed"])
    for r in rows:
        writer.writerow(
            [
                r["roll_no"],
                r["name"],
                r["attended"],
                r["total"],
                f"{r['percent']:.1f}",
                r["status"],
                r["needed"],
            ]
        )
    return buf.getvalue()
