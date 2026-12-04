from datetime import date

import numpy as np

from src.database import db
from src.services.errors import ServiceError
from src.services.face_encoder import get_encoder
from src.services.face_match import match_faces, passes_detection_gate
from src.utils.timeutil import today_ist

MAX_PHOTOS = 6
MAX_FILE_BYTES = 10 * 1024 * 1024
_VALID_STATUSES = {"present", "absent", "pending_review"}


def require_teacher_subject(teacher_id: int, subject_id: int) -> dict:
    """Return the subject if owned by teacher_id, else raise ServiceError."""
    for subj in db.get_teacher_subjects(teacher_id):
        if subj["subject_id"] == subject_id:
            return subj
    raise ServiceError("Subject not found")


def analyze_photos(teacher_id: int, subject_id: int, images: list[np.ndarray]) -> dict:
    """Detect and match faces across 1 to 6 classroom photos."""
    require_teacher_subject(teacher_id, subject_id)
    if not images or len(images) > MAX_PHOTOS:
        raise ServiceError(f"Add between 1 and {MAX_PHOTOS} photos to analyze")

    enrolled = db.get_enrolled_students(subject_id)
    candidates = db.get_subject_face_embeddings(subject_id)
    enrolled_face_ids = {c["student_id"] for c in candidates}
    student_by_id = {s["student_id"]: s for s in enrolled}

    encoder = get_encoder()
    faces_by_photo = [encoder.detect(img, det_size=(1280, 1280)) for img in images]

    total_detected = sum(len(f) for f in faces_by_photo)
    valid_count = sum(
        1 for faces in faces_by_photo for face in faces if passes_detection_gate(face)
    )
    ignored = total_detected - valid_count

    matches = match_faces(faces_by_photo, candidates)
    matched_by_student = {}
    unmatched = 0
    boxes = []
    for m in matches:
        face = faces_by_photo[m.photo_index][m.face_index]
        if m.student_id is None:
            unmatched += 1
            label = ""
        else:
            matched_by_student[m.student_id] = m
            label = student_by_id[m.student_id]["roll_no"]
        boxes.append(
            {
                "photo_index": m.photo_index,
                "box": face.box,
                "label": label,
                "status": m.status,
            }
        )

    rows = []
    for stud in sorted(enrolled, key=lambda s: s["roll_no"]):
        sid = stud["student_id"]
        match = matched_by_student.get(sid)
        status = match.status if match else "absent"
        confidence = round(match.similarity, 4) if match else None
        rows.append(
            {
                "student_id": sid,
                "name": stud["name"],
                "roll_no": stud["roll_no"],
                "status": status,
                "original_status": status,
                "confidence": confidence,
                "method": "face",
                "photo_index": match.photo_index if match else None,
                "has_face_enrolled": sid in enrolled_face_ids,
            }
        )

    return {
        "rows": rows,
        "faces_total": total_detected,
        "faces_ignored": ignored,
        "faces_unmatched": unmatched,
        "boxes": boxes,
    }


def existing_attendance(
    teacher_id: int, subject_id: int, attendance_date: date
) -> list[dict]:
    """Return any attendance rows already saved for subject_id on attendance_date."""
    require_teacher_subject(teacher_id, subject_id)
    return db.get_attendance_for_date(subject_id, attendance_date)


def save_attendance(
    teacher_id: int, subject_id: int, attendance_date: date, rows: list[dict]
) -> dict:
    """Validate and upsert attendance rows for every student in a subject."""
    require_teacher_subject(teacher_id, subject_id)
    if attendance_date > today_ist():
        raise ServiceError("Attendance date cannot be in the future")

    enrolled_ids = {s["student_id"] for s in db.get_enrolled_students(subject_id)}
    seen_ids = [r["student_id"] for r in rows]
    if len(seen_ids) != len(set(seen_ids)) or set(seen_ids) != enrolled_ids:
        raise ServiceError("Attendance must include every enrolled student once")

    existing_by_student = {
        r["student_id"]: r for r in db.get_attendance_for_date(subject_id, attendance_date)
    }

    payload = []
    counts = {"present": 0, "pending_review": 0, "absent": 0}
    for row in rows:
        sid = row["student_id"]
        status = row["status"]
        if status not in _VALID_STATUSES:
            raise ServiceError(f"Invalid status: {status}")
        original = row.get("original_status")
        method = row.get("method", "face")
        if original is not None and status != original and method != "manual":
            raise ServiceError("Overridden rows must have method='manual'")

        prev = existing_by_student.get(sid)
        if (
            prev is not None
            and prev.get("status") == "present"
            and prev.get("method") == "self"
            and method != "manual"
        ):
            final_status = "present"
            final_conf = prev.get("confidence")
            final_method = "self"
            final_liveness = prev.get("liveness_passed")
        else:
            final_status = status
            final_conf = row.get("confidence")
            final_method = method
            final_liveness = row.get("liveness_passed")

        counts[final_status] += 1
        payload.append(
            {
                "subject_id": subject_id,
                "student_id": sid,
                "attendance_date": attendance_date,
                "status": final_status,
                "confidence": final_conf,
                "method": final_method,
                "liveness_passed": final_liveness,
            }
        )

    db.upsert_attendance(payload)
    return counts
