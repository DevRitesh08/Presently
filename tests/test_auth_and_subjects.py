from datetime import datetime, timedelta, timezone

import pytest

from src.services import auth_service, subject_service, throttle
from src.services.errors import ServiceError


def test_password_bounds_and_verify():
    hashed = auth_service.hash_password("secret123", rounds=4)
    assert auth_service.verify_password("secret123", hashed) is True
    assert auth_service.verify_password("wrongpass", hashed) is False

    with pytest.raises(ServiceError):
        auth_service.hash_password("short", rounds=4)
    with pytest.raises(ServiceError):
        auth_service.hash_password("a" * 73, rounds=4)
    with pytest.raises(ServiceError):
        auth_service.hash_password("é" * 37, rounds=4)


def test_teacher_and_student_auth_and_no_secret_leak():
    teacher = auth_service.register_teacher(
        " Prof_Rao ", "Dr. Rao", "pass12345", "pass12345", rounds=4
    )
    assert teacher["username"] == "prof_rao"
    assert "password_hash" not in teacher

    with pytest.raises(ServiceError, match="taken"):
        auth_service.register_teacher("prof_rao", "Other", "pass12345", "pass12345", rounds=4)

    logged_t = auth_service.login_teacher("prof_rao", "pass12345")
    assert logged_t == teacher

    with pytest.raises(ServiceError, match="Invalid username or password"):
        auth_service.login_teacher("prof_rao", "wrongpass")

    student = auth_service.register_student(
        " cs2026-01 ", "Asha", "pass12345", "pass12345", rounds=4
    )
    assert student["roll_no"] == "CS2026-01"
    assert "password_hash" not in student
    assert "face_embedding" not in student

    with pytest.raises(ServiceError, match="already registered"):
        auth_service.register_student("CS2026-01", "Dup", "pass12345", "pass12345", rounds=4)

    logged_s = auth_service.login_student("cs2026-01", "pass12345")
    assert logged_s == student


def test_login_throttling_clock_and_reset():
    t0 = datetime(2026, 6, 1, 10, 0, tzinfo=timezone.utc)
    key = ("teacher", "missing_user")
    for i in range(5):
        throttle.record_failure(key, now=t0 + timedelta(minutes=i))

    with pytest.raises(ServiceError, match="Too many failed"):
        throttle.check_allowed(key, now=t0 + timedelta(minutes=6))

    # Independent key is unaffected.
    throttle.check_allowed(("student", "CS01"), now=t0 + timedelta(minutes=6))

    # Lock expires 15 minutes after the oldest failure.
    throttle.check_allowed(key, now=t0 + timedelta(minutes=16))

    throttle.record_failure(key, now=t0 + timedelta(minutes=20))
    throttle.reset(key)
    throttle.check_allowed(key, now=t0 + timedelta(minutes=20))


def test_subject_create_retry_join_leave_and_records(monkeypatch, fake_db):
    t1 = auth_service.register_teacher("tea1", "Teacher 1", "pass12345", "pass12345", rounds=4)
    t2 = auth_service.register_teacher("tea2", "Teacher 2", "pass12345", "pass12345", rounds=4)

    codes = iter(["DUP111", "DUP111", "UNQ222"])
    monkeypatch.setattr(subject_service, "generate_join_code", lambda: next(codes))

    s1 = subject_service.create_subject(t1["teacher_id"], "CS101", "Intro CS")
    assert s1["join_code"] == "DUP111"
    s2 = subject_service.create_subject(t1["teacher_id"], "CS102", "Algorithms")
    assert s2["join_code"] == "UNQ222"

    stud = auth_service.register_student("CS01", "Asha", "pass12345", "pass12345", rounds=4)
    assert subject_service.preview_join_code("dup111")["subject_id"] == s1["subject_id"]

    with pytest.raises(ServiceError, match="No class found"):
        subject_service.preview_join_code("ZZZZZZ")

    subject_service.join_by_code(stud["student_id"], "dup111")
    with pytest.raises(ServiceError, match="already in this class"):
        subject_service.join_by_code(stud["student_id"], "DUP111")

    fake_db.upsert_attendance(
        [
            {
                "subject_id": s1["subject_id"],
                "student_id": stud["student_id"],
                "attendance_date": "2026-06-01",
                "status": "present",
                "confidence": 0.8,
            },
            {
                "subject_id": s1["subject_id"],
                "student_id": stud["student_id"],
                "attendance_date": "2026-06-02",
                "status": "absent",
                "confidence": None,
            },
        ]
    )

    t_subjs = subject_service.list_teacher_subjects(t1["teacher_id"])
    assert t_subjs[0]["student_count"] == 1
    assert t_subjs[0]["class_count"] == 2

    s_subjs = subject_service.list_student_subjects(stud["student_id"])
    assert s_subjs[0]["attended"] == 1
    assert s_subjs[0]["total"] == 2
    assert s_subjs[0]["percent"] == 50

    assert len(subject_service.list_subject_records(t1["teacher_id"])) == 2
    assert len(subject_service.list_subject_records(t2["teacher_id"])) == 0

    subject_service.leave_subject(stud["student_id"], s1["subject_id"])
    assert subject_service.list_student_subjects(stud["student_id"]) == []
