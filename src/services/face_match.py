from dataclasses import dataclass

from src.services.face_encoder.base import DetectedFace
from src.services.face_quality import cosine
from src.utils import config

HIGH_THRESHOLD = 0.50
LOW_THRESHOLD = 0.35
MARGIN = 0.05
MIN_DET_SCORE = 0.50
MIN_FACE_SIDE = 32


@dataclass
class MatchResult:
    """Result of matching one detected face against enrolled candidates."""

    student_id: int | None
    face_index: int
    photo_index: int
    similarity: float
    status: str  # "present" | "pending_review" | "unknown"


def passes_detection_gate(face: DetectedFace) -> bool:
    """Return True if a detected face meets classroom size and score minimums."""
    if face.score < MIN_DET_SCORE:
        return False
    x1, y1, x2, y2 = face.box
    return min(x2 - x1, y2 - y1) >= MIN_FACE_SIDE


def match_faces(
    faces_by_photo: list[list[DetectedFace]],
    candidates: list[dict],
    high_threshold: float | None = None,
    low_threshold: float | None = None,
    margin: float | None = None,
) -> list[MatchResult]:
    """Greedily match detected faces 1-to-1 against enrolled student embeddings."""
    if high_threshold is None:
        high_threshold = config.HIGH_THRESHOLD
    if low_threshold is None:
        low_threshold = config.LOW_THRESHOLD
    if margin is None:
        margin = config.MARGIN
    valid_faces: list[tuple[int, int, DetectedFace]] = []
    for p_idx, faces in enumerate(faces_by_photo):
        for f_idx, face in enumerate(faces):
            if passes_detection_gate(face):
                valid_faces.append((p_idx, f_idx, face))

    if not candidates:
        return [
            MatchResult(
                student_id=None,
                face_index=f_idx,
                photo_index=p_idx,
                similarity=0.0,
                status="unknown",
            )
            for p_idx, f_idx, _ in valid_faces
        ]

    # Score every (face, candidate) pair and keep per-face sorted scores for margin check.
    face_scores: dict[tuple[int, int], list[tuple[float, int]]] = {}
    pairs: list[tuple[float, int, int, int]] = []
    for p_idx, f_idx, face in valid_faces:
        scores = []
        for cand in candidates:
            sid = cand["student_id"]
            sim = cosine(face.embedding, cand["face_embedding"])
            scores.append((sim, sid))
            pairs.append((sim, sid, p_idx, f_idx))
        scores.sort(key=lambda item: (-item[0], item[1]))
        face_scores[(p_idx, f_idx)] = scores

    # Highest similarity wins; break ties deterministically by lower student, photo, face index.
    pairs.sort(key=lambda item: (-item[0], item[1], item[2], item[3]))

    used_faces: set[tuple[int, int]] = set()
    used_students: set[int] = set()
    assigned: dict[tuple[int, int], MatchResult] = {}

    for sim, sid, p_idx, f_idx in pairs:
        fkey = (p_idx, f_idx)
        if fkey in used_faces or sid in used_students:
            continue
        if sim < low_threshold:
            continue

        scores = face_scores[fkey]
        second_best = scores[1][0] if len(scores) >= 2 else None
        ambiguous = second_best is not None and (sim - second_best) < margin
        status = "present" if (sim >= high_threshold and not ambiguous) else "pending_review"

        used_faces.add(fkey)
        used_students.add(sid)
        assigned[fkey] = MatchResult(
            student_id=sid,
            face_index=f_idx,
            photo_index=p_idx,
            similarity=sim,
            status=status,
        )

    results = []
    for p_idx, f_idx, _ in valid_faces:
        fkey = (p_idx, f_idx)
        if fkey in assigned:
            results.append(assigned[fkey])
        else:
            best_sim = face_scores[fkey][0][0]
            results.append(
                MatchResult(
                    student_id=None,
                    face_index=f_idx,
                    photo_index=p_idx,
                    similarity=best_sim,
                    status="unknown",
                )
            )
    return results
