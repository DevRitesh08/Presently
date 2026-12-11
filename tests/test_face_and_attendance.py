import sys
from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from src.services import (
    attendance_service,
    auth_service,
    consent_service,
    enrollment_service,
    face_encoder,
    face_match,
    face_quality,
    records_service,
    review_service,
    subject_service,
)
from src.services.errors import ServiceError
from src.services.face_encoder.base import DetectedFace
from src.services.face_encoder.dlib_encoder import DlibEncoder
from src.services.face_encoder.fake_encoder import FakeEncoder, make_unit_vector
from src.services.face_encoder.insightface_encoder import InsightFaceEncoder
from src.utils import timeutil


def test_encoders_unit_and_missing_libs(monkeypatch):
    v = make_unit_vector(42)
    assert len(v) == 512
    assert abs(np.linalg.norm(v) - 1.0) < 1e-5

    f1 = DetectedFace((0, 0, 100, 100), 0.9, v)
    enc = FakeEncoder([[f1], []])
    assert enc.detect(np.zeros((10, 10, 3), dtype=np.uint8)) == [f1]
    assert enc.detect(np.zeros((10, 10, 3), dtype=np.uint8)) == []

    assert face_encoder.get_encoder() is face_encoder.get_encoder()

    monkeypatch.setitem(sys.modules, "insightface", None)
    monkeypatch.setitem(sys.modules, "insightface.app", None)
    with pytest.raises(ServiceError, match="insightface"):
        InsightFaceEncoder().detect(np.zeros((10, 10, 3), dtype=np.uint8))

    monkeypatch.setitem(sys.modules, "face_recognition", None)
    d = DlibEncoder()
    assert d.dim == 128
    with pytest.raises(ServiceError, match="face-recognition"):
        d.detect(np.zeros((10, 10, 3), dtype=np.uint8))


def test_face_quality_gates():
    v = make_unit_vector(1)
    assert abs(face_quality.cosine(v, v) - 1.0) < 1e-5
    assert abs(np.linalg.norm(face_quality.mean_embedding([v, v])) - 1.0) < 1e-5

    rng = np.random.default_rng(0)
    sharp_img = rng.integers(0, 255, size=(200, 200, 3), dtype=np.uint8)
    flat_img = np.full((200, 200, 3), 120, dtype=np.uint8)

    with pytest.raises(ServiceError, match="No face"):
        face_quality.check_photo(sharp_img, [])
    with pytest.raises(ServiceError, match="Multiple"):
        face_quality.check_photo(
            sharp_img,
            [DetectedFace((0, 0, 100, 100), 0.9, v), DetectedFace((0, 0, 100, 100), 0.9, v)],
        )
    with pytest.raises(ServiceError, match="confidence"):
        face_quality.check_photo(sharp_img, [DetectedFace((0, 0, 100, 100), 0.3, v)])
    with pytest.raises(ServiceError, match="too small"):
        face_quality.check_photo(sharp_img, [DetectedFace((0, 0, 40, 40), 0.9, v)])
    with pytest.raises(ServiceError, match="blurry"):
        face_quality.check_photo(flat_img, [DetectedFace((0, 0, 120, 120), 0.9, v)])

    good = DetectedFace((10, 10, 150, 150), 0.95, v)
    assert face_quality.check_photo(sharp_img, [good]) == good

    # Canonical 160x160 resize keeps mobile selfies crisp even if large smooth crops are used.
    soft_portrait = np.full((320, 320, 3), 160, dtype=np.uint8)
    soft_portrait[100:125, 110:145] = 45
    soft_portrait[100:125, 175:210] = 45
    soft_portrait[185:200, 125:195] = 75
    assert face_quality.sharpness(soft_portrait, (40, 40, 280, 280)) >= face_quality.MIN_SHARPNESS


def test_consent_and_enrollment_flow(monkeypatch, fake_db):
    s1 = auth_service.register_student("CS01", "Asha", "pass12345", "pass12345", rounds=4)
    s2 = auth_service.register_student("CS02", "Rohan", "pass12345", "pass12345", rounds=4)
    img = np.zeros((120, 120, 3), dtype=np.uint8)

    with pytest.raises(ServiceError, match="consent"):
        enrollment_service.check_enrollment_photo(s1["student_id"], img)

    fixed_now = datetime(2026, 6, 1, 10, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(consent_service, "now_ist", lambda: fixed_now)
    updated = consent_service.grant_consent(s1["student_id"])
    assert consent_service.has_consent(updated) is True

    v1 = make_unit_vector(10)
    v_other = make_unit_vector(99)
    with pytest.raises(ServiceError, match="between 3 and 5"):
        enrollment_service.enroll_face(s1["student_id"], [v1, v1])

    with pytest.raises(ServiceError, match="Photo 3"):
        enrollment_service.enroll_face(s1["student_id"], [v1, v1, v_other])

    res = enrollment_service.enroll_face(s1["student_id"], [v1, v1, v1])
    assert res == {"enrolled": True, "photos_used": 3}

    consent_service.grant_consent(s2["student_id"])
    with pytest.raises(ServiceError, match="already enrolled"):
        enrollment_service.enroll_face(s2["student_id"], [v1, v1, v1])

    consent_service.delete_face_data(s1["student_id"])
    status = enrollment_service.get_enrollment_status(s1["student_id"])
    assert status["enrolled"] is False
    assert status["consent_at"] is None


def test_face_match_rules_and_tiebreaks():
    v1 = np.asarray(make_unit_vector(1), dtype=np.float32)
    v2 = np.asarray(make_unit_vector(2), dtype=np.float32)
    v_unknown = make_unit_vector(3)

    # Construct ambiguous vector midway between v1 and v2.
    ambig = v1 + v2
    ambig = (ambig / np.linalg.norm(ambig)).tolist()
    mid = (0.42 * v1 + np.sqrt(1 - 0.42**2) * np.asarray(make_unit_vector(4))).tolist()

    cands = [
        {"student_id": 1, "face_embedding": v1.tolist()},
        {"student_id": 2, "face_embedding": v2.tolist()},
    ]
    faces = [
        [
            DetectedFace((0, 0, 50, 50), 0.9, v1.tolist()),
            DetectedFace((60, 0, 110, 50), 0.9, v_unknown),
            DetectedFace((0, 0, 10, 10), 0.9, v2.tolist()),  # dropped: tiny box
        ],
        [
            DetectedFace((0, 0, 50, 50), 0.9, mid),
        ],
    ]
    results = face_match.match_faces(
        faces, cands, high_threshold=0.50, low_threshold=0.35, margin=0.05
    )
    by_pair = {(r.photo_index, r.face_index): r for r in results}
    assert by_pair[(0, 0)].student_id == 1 and by_pair[(0, 0)].status == "present"
    assert by_pair[(0, 1)].status == "unknown"
    assert (0, 2) not in by_pair

    # Margin ambiguity forces pending_review even above high threshold.
    ambig_res = face_match.match_faces(
        [[DetectedFace((0, 0, 50, 50), 0.9, ambig)]],
        cands,
        high_threshold=0.50,
        low_threshold=0.35,
        margin=0.05,
    )
    assert ambig_res[0].status == "pending_review"


def test_attendance_review_and_records(monkeypatch, fake_db):
    t = auth_service.register_teacher("tea1", "Teacher 1", "pass12345", "pass12345", rounds=4)
    subj = subject_service.create_subject(t["teacher_id"], "CS101", "Intro CS")
    s1 = auth_service.register_student("CS01", "Asha", "pass12345", "pass12345", rounds=4)
    s2 = auth_service.register_student("CS02", "Rohan", "pass12345", "pass12345", rounds=4)
    subject_service.join_by_code(s1["student_id"], subj["join_code"])
    subject_service.join_by_code(s2["student_id"], subj["join_code"])

    v1 = make_unit_vector(5)
    fake_db.set_face_embedding(s1["student_id"], v1)

    enc = FakeEncoder([[DetectedFace((10, 10, 100, 100), 0.9, v1)]])
    monkeypatch.setattr(attendance_service, "get_encoder", lambda: enc)

    img = np.zeros((200, 200, 3), dtype=np.uint8)
    with pytest.raises(ServiceError, match="between 1 and 6"):
        attendance_service.analyze_photos(t["teacher_id"], subj["subject_id"], [])

    analysis = attendance_service.analyze_photos(t["teacher_id"], subj["subject_id"], [img])
    rows = {r["student_id"]: r for r in analysis["rows"]}
    assert rows[s1["student_id"]]["status"] == "present"
    assert rows[s2["student_id"]]["status"] == "absent"
    assert rows[s2["student_id"]]["has_face_enrolled"] is False

    today = timeutil.today_ist()
    with pytest.raises(ServiceError, match="future"):
        attendance_service.save_attendance(
            t["teacher_id"], subj["subject_id"], today + timedelta(days=1), analysis["rows"]
        )

    # Mark s2 as pending_review manually and save.
    rows[s2["student_id"]]["status"] = "pending_review"
    rows[s2["student_id"]]["method"] = "manual"
    counts = attendance_service.save_attendance(
        t["teacher_id"], subj["subject_id"], today, list(rows.values())
    )
    assert counts == {"present": 1, "pending_review": 1, "absent": 0}
    assert review_service.pending_count(t["teacher_id"]) == 1

    pending = review_service.list_pending(t["teacher_id"])
    review_service.resolve(t["teacher_id"], pending[0]["id"], approve=True)
    assert review_service.pending_count(t["teacher_id"]) == 0

    detail = records_service.date_detail(t["teacher_id"], subj["subject_id"], today)
    csv_text = records_service.to_csv(detail)
    assert "CS01" in csv_text and "CS02" in csv_text
