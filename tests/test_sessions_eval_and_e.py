import random
from datetime import datetime, timedelta, timezone

import numpy as np
import pytest
from PIL import Image

from scripts.eval_report import build_evaluation_markdown
from src.eval import dataset, embed, metrics
from src.services import (
    analytics_service,
    attendance_service,
    auth_service,
    consent_service,
    evaluation_service,
    liveness_service,
    privacy_service,
    qr_service,
    self_checkin_service,
    session_service,
    shortage_service,
    subject_service,
)
from src.services.errors import ServiceError
from src.services.face_encoder.base import DetectedFace
from src.services.face_encoder.fake_encoder import FakeEncoder, make_unit_vector
from src.utils import timeutil


def test_sessions_qr_liveness_and_self_checkin(monkeypatch, fake_db):
    t = auth_service.register_teacher("tea1", "Teacher 1", "pass12345", "pass12345", rounds=4)
    subj = subject_service.create_subject(t["teacher_id"], "CS101", "Intro CS")
    s1 = auth_service.register_student("CS01", "Asha", "pass12345", "pass12345", rounds=4)
    subject_service.join_by_code(s1["student_id"], subj["join_code"])

    now = datetime(2026, 6, 10, 9, 0, tzinfo=timezone.utc)
    sess = session_service.open_session(t["teacher_id"], subj["subject_id"], minutes=10, now=now)
    tok = qr_service.make_token(sess["qr_secret"], now.timestamp())
    assert qr_service.verify_token(sess["qr_secret"], tok, now.timestamp() + 30)
    assert not qr_service.verify_token(sess["qr_secret"], tok, now.timestamp() + 90)
    assert qr_service.parse_checkin(f"{sess['session_id']}.{tok}") == (sess["session_id"], tok)
    assert qr_service.parse_checkin("bad") is None

    # Ineligible before consent & face enrollment.
    with pytest.raises(ServiceError, match="Enroll your face"):
        self_checkin_service.begin(s1["student_id"], sess["session_id"], tok, now=now)

    consent_service.grant_consent(s1["student_id"])
    v1 = make_unit_vector(21)
    fake_db.set_face_embedding(s1["student_id"], v1)

    with pytest.raises(ServiceError, match="expired"):
        self_checkin_service.begin(s1["student_id"], sess["session_id"], "WRONGTOKEN", now=now)

    challenge = self_checkin_service.begin(s1["student_id"], sess["session_id"], tok, now=now)
    turn_yaw = -20.0 if challenge["kind"] == "turn_left" else 20.0
    enc = FakeEncoder(
        [
            [DetectedFace((0, 0, 100, 100), 0.9, v1, yaw=0.0)],
            [DetectedFace((0, 0, 100, 100), 0.9, v1, yaw=turn_yaw)],
        ]
    )
    monkeypatch.setattr(self_checkin_service, "get_encoder", lambda: enc)
    img = np.zeros((120, 120, 3), dtype=np.uint8)
    out = self_checkin_service.submit(
        s1["student_id"], sess["session_id"], challenge, img, img, now=now + timedelta(seconds=5)
    )
    assert out["status"] == "present"

    # Group attendance save preserves method='self' when not explicitly overridden.
    attendance_service.save_attendance(
        t["teacher_id"],
        subj["subject_id"],
        now.date(),
        [
            {
                "student_id": s1["student_id"],
                "status": "absent",
                "original_status": "absent",
                "method": "face",
            }
        ],
    )
    rows = fake_db.get_attendance_for_date(subj["subject_id"], now.date())
    assert rows[0]["status"] == "present" and rows[0]["method"] == "self"

    # Liveness failure messages & 3-attempt lockout.
    ch_left = {"nonce": "n", "kind": "turn_left", "expires_at": now + timedelta(seconds=60)}
    with pytest.raises(ServiceError, match="wrong way"):
        liveness_service.check_challenge(
            ch_left,
            [DetectedFace((0, 0, 100, 100), 0.9, v1, yaw=0.0)],
            [DetectedFace((0, 0, 100, 100), 0.9, v1, yaw=20.0)],
            now=now,
        )
    kinds = {liveness_service.new_challenge(random.Random(i), now=now)["kind"] for i in range(20)}
    assert kinds == {"turn_left", "turn_right"}


def test_eval_dataset_cache_metrics_and_markdown(tmp_path):
    eval_root = tmp_path / "eval"
    ds_dir = eval_root / "sample"
    for person in ("alice", "bob"):
        pdir = ds_dir / person
        pdir.mkdir(parents=True)
        for i in range(4):
            Image.new("RGB", (64, 64), color=(i * 40, 20, 20)).save(pdir / f"img_{i}.png")
    (ds_dir / "too_few").mkdir()
    Image.new("RGB", (64, 64)).save(ds_dir / "too_few" / "only_one.png")

    with pytest.raises(ServiceError):
        dataset.safe_dataset_path("../escape", root=eval_root)

    loaded = dataset.load_dataset(dataset.safe_dataset_path("sample", root=eval_root))
    assert list(loaded.keys()) == ["alice", "bob"]

    va = make_unit_vector(1)
    vb = make_unit_vector(2)
    # 8 calls for 8 images; second call hits cache without touching encoder.
    enc = FakeEncoder(
        [[DetectedFace((0, 0, 40, 40), 0.9, va)] for _ in range(4)]
        + [[DetectedFace((0, 0, 40, 40), 0.9, vb)] for _ in range(4)]
    )
    cache_dir = tmp_path / "cache"
    embs1, stats1 = embed.embed_dataset(enc, "fake", loaded, cache_dir=cache_dir)
    embs2, _ = embed.embed_dataset(FakeEncoder([]), "fake", loaded, cache_dir=cache_dir)
    assert stats1["images_used"] == 8
    assert set(embs1.keys()) == set(embs2.keys())

    genuine, impostor = metrics.pair_scores(embs1)
    curve = metrics.far_frr_curve(genuine, impostor)
    eer, _ = metrics.equal_error_rate(curve)
    assert eer < 0.05
    idr = metrics.identification(embs1, k_enroll=3, threshold=0.5)
    assert idr["accuracy"] == 1.0

    md = build_evaluation_markdown(
        {
            "dataset": "sample",
            "encoder": "fake",
            "dim": 512,
            "people_count": 2,
            "stats": stats1,
            "genuine_pairs": len(genuine),
            "impostor_pairs": len(impostor),
            "eer": eer,
            "eer_threshold": 0.5,
            "recommendations": metrics.recommend_thresholds(curve),
            "identification_default": idr,
        }
    )
    assert "Evaluation Report" in md and "sample" in md


def test_shortage_analytics_and_privacy(fake_db):
    assert shortage_service.classes_needed(10, 10) == 0
    assert shortage_service.classes_needed(6, 10) == 6
    assert shortage_service.classes_needed(0, 4) == 12
    assert shortage_service.status_for(75.0) == "Watch"
    assert shortage_service.status_for(80.0) == "OK"
    assert shortage_service.status_for(74.9) == "Shortage"

    t = auth_service.register_teacher("tea1", "Teacher 1", "pass12345", "pass12345", rounds=4)
    subj = subject_service.create_subject(t["teacher_id"], "CS101", "Intro CS")
    s1 = auth_service.register_student("CS01", "Asha", "pass12345", "pass12345", rounds=4)
    subject_service.join_by_code(s1["student_id"], subj["join_code"])

    fake_db.upsert_attendance(
        [
            {
                "subject_id": subj["subject_id"],
                "student_id": s1["student_id"],
                "attendance_date": "2026-06-01",
                "status": "present",
                "confidence": 0.82,
                "method": "face",
            },
            {
                "subject_id": subj["subject_id"],
                "student_id": s1["student_id"],
                "attendance_date": "2026-06-02",
                "status": "pending_review",
                "confidence": 0.40,
                "method": "manual",
            },
        ]
    )

    short_rows = shortage_service.subject_shortage(t["teacher_id"], subj["subject_id"])
    assert short_rows[0]["attended"] == 1
    assert short_rows[0]["total"] == 2
    assert short_rows[0]["status"] == "Shortage"
    assert analytics_service.confidence_summary(t["teacher_id"], subj["subject_id"])["mean"] == 0.82
    assert analytics_service.method_split(t["teacher_id"], subj["subject_id"])["manual"] == 1

    exported = privacy_service.export_my_data(s1["student_id"])
    assert "password_hash" not in exported
    assert "face_embedding" not in exported
    assert exported["roll_no"] == "CS01"

    with pytest.raises(ServiceError, match="Incorrect password"):
        privacy_service.delete_account(s1["student_id"], "wrongpass")

    privacy_service.delete_account(s1["student_id"], "pass12345")
    assert fake_db.get_student(s1["student_id"]) is None
    assert fake_db.get_student_attendance(s1["student_id"]) == []
