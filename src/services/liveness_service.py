import random
import secrets
from datetime import datetime, timedelta

from src.services.errors import ServiceError
from src.services.face_encoder.base import DetectedFace
from src.services.face_quality import cosine
from src.utils.timeutil import now_ist

YAW_SIGN = 1
CHALLENGE_TTL_SECONDS = 60
MIN_DET_SCORE = 0.60
MIN_FACE_SIDE = 80
MIN_SAME_PERSON = 0.50
MIN_YAW_CHANGE = 15.0


def new_challenge(
    rng: random.Random | None = None, now: datetime | None = None
) -> dict:
    """Create a 60-second head-turn liveness challenge."""
    picker = rng or random.SystemRandom()
    current = now or now_ist()
    return {
        "nonce": secrets.token_urlsafe(12),
        "kind": picker.choice(["turn_left", "turn_right"]),
        "expires_at": current + timedelta(seconds=CHALLENGE_TTL_SECONDS),
    }


def _check_single_face(faces: list[DetectedFace], label: str) -> DetectedFace:
    if not faces:
        raise ServiceError(f"No face detected in {label} photo.")
    if len(faces) > 1:
        raise ServiceError(f"Multiple faces detected in {label} photo.")
    face = faces[0]
    if face.score < MIN_DET_SCORE:
        raise ServiceError(f"{label.capitalize()} photo is unclear. Try again.")
    x1, y1, x2, y2 = face.box
    if min(x2 - x1, y2 - y1) < MIN_FACE_SIDE:
        raise ServiceError(f"Face is too small in {label} photo. Move closer.")
    return face


def check_challenge(
    challenge: dict,
    neutral_faces: list[DetectedFace],
    action_faces: list[DetectedFace],
    now: datetime | None = None,
) -> float:
    """Verify expiry, single face, identity match, and directional head turn."""
    current = now or now_ist()
    if current > challenge["expires_at"]:
        raise ServiceError("Liveness challenge expired. Start a new check-in.")

    neutral = _check_single_face(neutral_faces, "neutral")
    action = _check_single_face(action_faces, "action")

    same_sim = cosine(neutral.embedding, action.embedding)
    if same_sim < MIN_SAME_PERSON:
        raise ServiceError("Both photos must show the same person.")

    if neutral.yaw is None or action.yaw is None:
        raise ServiceError("Could not read head pose. Look clearly at the camera.")

    delta = (action.yaw - neutral.yaw) * YAW_SIGN
    if challenge["kind"] == "turn_left":
        if delta >= MIN_YAW_CHANGE:
            raise ServiceError("Turned the wrong way. Turn your head left.")
        if delta > -MIN_YAW_CHANGE:
            raise ServiceError("Did not turn far enough left. Turn clearly and retake.")
    else:
        if delta <= -MIN_YAW_CHANGE:
            raise ServiceError("Turned the wrong way. Turn your head right.")
        if delta < MIN_YAW_CHANGE:
            raise ServiceError("Did not turn far enough right. Turn clearly and retake.")

    return same_sim
