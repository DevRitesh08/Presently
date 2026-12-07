from src.database import db
from src.services.attendance_service import require_teacher_subject
from src.services.shortage_service import subject_shortage
from src.utils import config


def attendance_trend(teacher_id: int, subject_id: int) -> list[dict]:
    """Return daily attendance percentages for a subject, oldest date first."""
    require_teacher_subject(teacher_id, subject_id)
    logs = db.get_subject_attendance(subject_id)
    by_date: dict[str, dict[str, int]] = {}
    for row in logs:
        day = str(row["attendance_date"])[:10]
        entry = by_date.setdefault(day, {"present": 0, "total": 0})
        entry["total"] += 1
        if row.get("status") == "present":
            entry["present"] += 1

    trend = []
    for day in sorted(by_date.keys()):
        entry = by_date[day]
        total = entry["total"]
        present = entry["present"]
        pct = round(100.0 * present / total, 1) if total > 0 else 0.0
        trend.append({"date": day, "present": present, "total": total, "percent": pct})
    return trend


def student_bands(teacher_id: int, subject_id: int) -> dict[str, int]:
    """Bucket enrolled students with classes held into attendance bands."""
    rows = subject_shortage(teacher_id, subject_id)
    bands = {"below_60": 0, "60_to_75": 0, "75_to_90": 0, "90_and_up": 0}
    for row in rows:
        if row["total"] == 0:
            continue
        pct = row["percent"]
        if pct < 60.0:
            bands["below_60"] += 1
        elif pct < 75.0:
            bands["60_to_75"] += 1
        elif pct < 90.0:
            bands["75_to_90"] += 1
        else:
            bands["90_and_up"] += 1
    return bands


def method_split(teacher_id: int, subject_id: int) -> dict[str, int]:
    """Count attendance records by marking method (face, manual, self)."""
    require_teacher_subject(teacher_id, subject_id)
    counts = {"face": 0, "manual": 0, "self": 0}
    for row in db.get_subject_attendance(subject_id):
        method = row.get("method") or "face"
        counts[method] = counts.get(method, 0) + 1
    return counts


def confidence_summary(teacher_id: int, subject_id: int) -> dict[str, float | None]:
    """Return mean and minimum confidence for face-matched present rows."""
    require_teacher_subject(teacher_id, subject_id)
    scores = [
        float(row["confidence"])
        for row in db.get_subject_attendance(subject_id)
        if row.get("status") == "present"
        and row.get("method") in ("face", "self")
        and row.get("confidence") is not None
    ]
    if not scores:
        return {"mean": None, "min": None}
    return {"mean": round(sum(scores) / len(scores), 4), "min": round(min(scores), 4)}


def low_attendance(
    teacher_id: int, subject_id: int, limit: float | None = None
) -> list[dict]:
    """Return students strictly below the attendance threshold with total > 0."""
    target = config.SHORTAGE_PERCENT if limit is None else float(limit)
    return [
        row
        for row in subject_shortage(teacher_id, subject_id, limit=target)
        if row["total"] > 0 and row["percent"] < target
    ]
