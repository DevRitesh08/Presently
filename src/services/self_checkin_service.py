from datetime import datetime

import numpy as np

from src.database import db
from src.services.consent_service import has_consent
from src.services.errors import ServiceError
from src.services.face_encoder import get_encoder
from src.services.face_quality import cosine
from src.services.liveness_service import check_challenge, new_challenge
from src.services.qr_service import verify_token
from src.utils import config
from src.utils.timeutil import now_ist

MAX_ATTEMPTS = 3

# In-process stores; a multi-worker or FastAPI setup would move these to Redis or Postgres.
_CHALLENGES: dict[str, dict] = {}
_ATTEMPTS: dict[tuple[int, int], int] = {}


def _parse_ts(value) -> datetime:
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def _require_open_session(session_id: int, current: datetime) -> dict:
    sess = db.get_session(session_id)
    if not sess or sess.get("closed_early"):
        raise ServiceError("This class session is closed.")
    if _parse_ts(sess["closes_at"]) <= current:
        raise ServiceError("This class session has ended.")
    return sess


def begin(
    student_id: int, session_id: int, token: str, now: datetime | None = None
) -> dict:
    """Validate eligibility and rotating QR token, then issue a liveness challenge."""
    current = now or now_ist()
    if _ATTEMPTS.get((student_id, session_id), 0) >= MAX_ATTEMPTS:
        raise ServiceError("Too many tries. Ask your teacher to mark you.")

    student = db.get_student(student_id)
    stored_vec = db.get_face_embedding(student_id)
    if not has_consent(student) or stored_vec is None:
        raise ServiceError("Enroll your face on the Face profile page first.")

    sess = _require_open_session(session_id, current)
    if not verify_token(sess.get("qr_secret", ""), token, current.timestamp()):
        raise ServiceError("That QR code has expired. Scan the new one on the board.")

    enrolled_ids = {s["subject_id"] for s in db.get_student_subjects(student_id)}
    if sess["subject_id"] not in enrolled_ids:
        raise ServiceError("You are not enrolled in this subject.")

    for row in db.get_attendance_for_date(sess["subject_id"], sess["attendance_date"]):
        if row["student_id"] == student_id and row.get("status") == "present":
            raise ServiceError("You are already marked present today.")

    challenge = new_challenge(now=current)
    _CHALLENGES[challenge["nonce"]] = {
        **challenge,
        "student_id": student_id,
        "session_id": session_id,
    }
    return challenge


def submit(
    student_id: int,
    session_id: int,
    challenge: dict,
    neutral_img: np.ndarray,
    action_img: np.ndarray,
    now: datetime | None = None,
) -> dict:
    """Run liveness and 1:1 face verification, then mark self check-in attendance."""
    current = now or now_ist()
    key = (student_id, session_id)
    if _ATTEMPTS.get(key, 0) >= MAX_ATTEMPTS:
        raise ServiceError("Too many tries. Ask your teacher to mark you.")

    nonce = (challenge or {}).get("nonce", "")
    stored_challenge = _CHALLENGES.pop(nonce, None)
    if (
        not stored_challenge
        or stored_challenge["student_id"] != student_id
        or stored_challenge["session_id"] != session_id
    ):
        raise ServiceError("Invalid or already used challenge. Start again.")

    sess = _require_open_session(session_id, current)
    stored_vec = db.get_face_embedding(student_id)
    if stored_vec is None:
        raise ServiceError("No enrolled face profile found.")

    try:
        encoder = get_encoder()
        neutral_faces = encoder.detect(neutral_img)
        action_faces = encoder.detect(action_img)
        check_challenge(stored_challenge, neutral_faces, action_faces, now=current)

        sim = cosine(neutral_faces[0].embedding, stored_vec)
        if sim < config.HIGH_THRESHOLD:
            raise ServiceError("Face did not match your enrolled profile.")
    except ServiceError:
        _ATTEMPTS[key] = _ATTEMPTS.get(key, 0) + 1
        raise

    confidence = round(sim, 4)
    db.upsert_attendance(
        [
            {
                "subject_id": sess["subject_id"],
                "student_id": student_id,
                "attendance_date": sess["attendance_date"],
                "status": "present",
                "confidence": confidence,
                "method": "self",
                "liveness_passed": True,
            }
        ]
    )
    return {"status": "present", "confidence": confidence}
