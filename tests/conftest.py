from datetime import date, datetime, timezone

import pytest

from src.database import db
from src.services import self_checkin_service, throttle
from src.services.face_encoder import get_encoder_by_name
from src.utils import config


def _iso_date(value: date | str) -> str:
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value)[:10]


class FakeDB:
    """In-memory replacement for src.database.db functions during offline tests."""

    def __init__(self) -> None:
        self.teachers: dict[int, dict] = {}
        self.students: dict[int, dict] = {}
        self.subjects: dict[int, dict] = {}
        self.enrollments: list[tuple[int, int]] = []
        self.attendance: dict[tuple[int, int, str], dict] = {}
        self.sessions: dict[int, dict] = {}
        self._seq = {
            "teacher": 0,
            "student": 0,
            "subject": 0,
            "attendance": 0,
            "session": 0,
        }

    def _next(self, key: str) -> int:
        self._seq[key] += 1
        return self._seq[key]

    def create_teacher(self, username: str, password_hash: str, name: str) -> dict:
        if any(t["username"] == username for t in self.teachers.values()):
            raise db.DuplicateError("username exists")
        tid = self._next("teacher")
        row = {
            "teacher_id": tid,
            "username": username,
            "password_hash": password_hash,
            "name": name,
        }
        self.teachers[tid] = row
        return row.copy()

    def get_teacher_by_username(self, username: str) -> dict | None:
        for row in self.teachers.values():
            if row["username"] == username:
                return row.copy()
        return None

    def create_student(self, roll_no: str, name: str, password_hash: str) -> dict:
        if any(s["roll_no"] == roll_no for s in self.students.values()):
            raise db.DuplicateError("roll_no exists")
        sid = self._next("student")
        row = {
            "student_id": sid,
            "roll_no": roll_no,
            "name": name,
            "password_hash": password_hash,
            "face_embedding": None,
            "consent_at": None,
        }
        self.students[sid] = row
        return {k: v for k, v in row.items() if k != "face_embedding"}

    def get_student(self, student_id: int) -> dict | None:
        row = self.students.get(student_id)
        if not row:
            return None
        return {
            "student_id": row["student_id"],
            "roll_no": row["roll_no"],
            "name": row["name"],
            "consent_at": row["consent_at"],
        }

    def get_student_by_roll_no(self, roll_no: str) -> dict | None:
        for row in self.students.values():
            if row["roll_no"] == roll_no:
                return {
                    "student_id": row["student_id"],
                    "roll_no": row["roll_no"],
                    "name": row["name"],
                    "password_hash": row["password_hash"],
                    "consent_at": row["consent_at"],
                }
        return None

    def get_student_with_password(self, student_id: int) -> dict | None:
        row = self.students.get(student_id)
        if not row:
            return None
        return {
            "student_id": row["student_id"],
            "roll_no": row["roll_no"],
            "name": row["name"],
            "password_hash": row["password_hash"],
            "consent_at": row["consent_at"],
        }

    def delete_student(self, student_id: int) -> None:
        self.students.pop(student_id, None)
        self.enrollments = [p for p in self.enrollments if p[1] != student_id]
        for key in [k for k in self.attendance if k[1] == student_id]:
            self.attendance.pop(key, None)

    def create_subject(
        self, subject_code: str, name: str, join_code: str, teacher_id: int
    ) -> dict:
        if any(s["join_code"] == join_code for s in self.subjects.values()):
            raise db.DuplicateError("join_code exists")
        sid = self._next("subject")
        row = {
            "subject_id": sid,
            "subject_code": subject_code,
            "name": name,
            "join_code": join_code,
            "teacher_id": teacher_id,
        }
        self.subjects[sid] = row
        return row.copy()

    def get_subject_by_join_code(self, join_code: str) -> dict | None:
        for row in self.subjects.values():
            if row["join_code"] == join_code:
                return row.copy()
        return None

    def get_teacher_subjects(self, teacher_id: int) -> list[dict]:
        return [r.copy() for r in self.subjects.values() if r["teacher_id"] == teacher_id]

    def enroll(self, subject_id: int, student_id: int) -> None:
        pair = (subject_id, student_id)
        if pair in self.enrollments:
            raise db.DuplicateError("already enrolled")
        self.enrollments.append(pair)

    def unenroll(self, subject_id: int, student_id: int) -> None:
        pair = (subject_id, student_id)
        if pair in self.enrollments:
            self.enrollments.remove(pair)

    def get_student_subjects(self, student_id: int) -> list[dict]:
        sids = [sub for sub, stu in self.enrollments if stu == student_id]
        return [self.subjects[s].copy() for s in sids if s in self.subjects]

    def get_enrolled_students(self, subject_id: int) -> list[dict]:
        stids = [stu for sub, stu in self.enrollments if sub == subject_id]
        return [self.get_student(s) for s in stids if s in self.students]

    def upsert_attendance(self, rows: list[dict]) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        for item in rows:
            day = _iso_date(item["attendance_date"])
            key = (item["subject_id"], item["student_id"], day)
            existing = self.attendance.get(key)
            if existing is not None:
                existing["status"] = item["status"]
                existing["confidence"] = item.get("confidence")
                existing["method"] = item.get("method", "face")
                existing["liveness_passed"] = item.get("liveness_passed")
                existing["marked_at"] = now_iso
            else:
                self.attendance[key] = {
                    "id": self._next("attendance"),
                    "subject_id": item["subject_id"],
                    "student_id": item["student_id"],
                    "attendance_date": day,
                    "status": item["status"],
                    "confidence": item.get("confidence"),
                    "method": item.get("method", "face"),
                    "liveness_passed": item.get("liveness_passed"),
                    "marked_at": now_iso,
                }

    def get_subject_attendance(self, subject_id: int) -> list[dict]:
        return [r.copy() for r in self.attendance.values() if r["subject_id"] == subject_id]

    def get_student_attendance(self, student_id: int) -> list[dict]:
        return [r.copy() for r in self.attendance.values() if r["student_id"] == student_id]

    def set_consent(self, student_id: int, consent_at) -> None:
        ts = consent_at.isoformat() if isinstance(consent_at, datetime) else str(consent_at)
        if student_id in self.students:
            self.students[student_id]["consent_at"] = ts

    def set_face_embedding(self, student_id: int, embedding: list[float] | None) -> None:
        if embedding is not None and len(embedding) != 512:
            raise ValueError("face_embedding must have length 512")
        if student_id in self.students:
            self.students[student_id]["face_embedding"] = (
                list(embedding) if embedding is not None else None
            )

    def get_face_embedding(self, student_id: int) -> list[float] | None:
        row = self.students.get(student_id)
        if not row or row["face_embedding"] is None:
            return None
        return list(row["face_embedding"])

    def get_all_face_embeddings(self, exclude_student_id: int | None = None) -> list[dict]:
        out = []
        for sid, row in self.students.items():
            if exclude_student_id is not None and sid == exclude_student_id:
                continue
            if row["face_embedding"] is not None:
                out.append({"student_id": sid, "face_embedding": list(row["face_embedding"])})
        return out

    def get_subject_face_embeddings(self, subject_id: int) -> list[dict]:
        enrolled = {stu for sub, stu in self.enrollments if sub == subject_id}
        out = []
        for sid in enrolled:
            row = self.students.get(sid)
            if row and row["face_embedding"] is not None:
                out.append({"student_id": sid, "face_embedding": list(row["face_embedding"])})
        return out

    def clear_face_data(self, student_id: int) -> None:
        if student_id in self.students:
            self.students[student_id]["face_embedding"] = None
            self.students[student_id]["consent_at"] = None

    def get_attendance_for_date(self, subject_id: int, attendance_date: date | str) -> list[dict]:
        day = _iso_date(attendance_date)
        return [
            r.copy()
            for r in self.attendance.values()
            if r["subject_id"] == subject_id and r["attendance_date"] == day
        ]

    def get_pending_reviews(self, teacher_id: int) -> list[dict]:
        out = []
        for row in self.attendance.values():
            if row["status"] != "pending_review":
                continue
            subj = self.subjects.get(row["subject_id"])
            if not subj or subj["teacher_id"] != teacher_id:
                continue
            stud = self.students.get(row["student_id"], {})
            out.append(
                {
                    "id": row["id"],
                    "subject_id": row["subject_id"],
                    "subject_name": subj["name"],
                    "student_id": row["student_id"],
                    "student_name": stud.get("name", ""),
                    "roll_no": stud.get("roll_no", ""),
                    "attendance_date": row["attendance_date"],
                    "confidence": row.get("confidence"),
                }
            )
        return sorted(out, key=lambda r: r["attendance_date"])

    def get_attendance_log(self, log_id: int) -> dict | None:
        for row in self.attendance.values():
            if row["id"] == log_id:
                subj = self.subjects.get(row["subject_id"], {})
                return {
                    "id": row["id"],
                    "subject_id": row["subject_id"],
                    "subjects": {"teacher_id": subj.get("teacher_id")},
                }
        return None

    def resolve_attendance(self, log_id: int, status: str) -> None:
        if status not in ("present", "absent"):
            raise ValueError("Invalid status")
        now_iso = datetime.now(timezone.utc).isoformat()
        for row in self.attendance.values():
            if row["id"] == log_id:
                row["status"] = status
                row["method"] = "manual"
                row["marked_at"] = now_iso
                return

    def count_pending_reviews(self, teacher_id: int) -> int:
        return len(self.get_pending_reviews(teacher_id))

    def create_session(
        self, subject_id: int, attendance_date: date | str, closes_at: datetime, qr_secret: str
    ) -> dict:
        sid = self._next("session")
        row = {
            "session_id": sid,
            "subject_id": subject_id,
            "attendance_date": _iso_date(attendance_date),
            "opens_at": datetime.now(timezone.utc).isoformat(),
            "closes_at": closes_at.isoformat(),
            "closed_early": False,
            "qr_secret": qr_secret,
        }
        self.sessions[sid] = row
        return row.copy()

    def get_session(self, session_id: int) -> dict | None:
        row = self.sessions.get(session_id)
        return row.copy() if row else None

    def get_open_session_for_subject(self, subject_id: int, now: datetime) -> dict | None:
        matches = []
        for row in self.sessions.values():
            if row["subject_id"] != subject_id or row["closed_early"]:
                continue
            closes = datetime.fromisoformat(str(row["closes_at"]))
            if closes > now:
                matches.append(row)
        if not matches:
            return None
        matches.sort(key=lambda r: r["session_id"], reverse=True)
        return matches[0].copy()

    def close_session(self, session_id: int, now: datetime) -> None:
        if session_id in self.sessions:
            self.sessions[session_id]["closed_early"] = True
            self.sessions[session_id]["closes_at"] = now.isoformat()

    def get_open_sessions_for_student(self, student_id: int, now: datetime) -> list[dict]:
        sids = {sub for sub, stu in self.enrollments if stu == student_id}
        out = []
        for row in self.sessions.values():
            if row["subject_id"] not in sids or row["closed_early"]:
                continue
            closes = datetime.fromisoformat(str(row["closes_at"]))
            if closes > now:
                subj = self.subjects.get(row["subject_id"], {})
                item = row.copy()
                item["subject_name"] = subj.get("name", "")
                item["subject_code"] = subj.get("subject_code", "")
                out.append(item)
        return sorted(out, key=lambda r: r["session_id"], reverse=True)


@pytest.fixture(autouse=True)
def fake_db(monkeypatch):
    """Replace Supabase calls and reset in-memory state for every test."""
    store = FakeDB()
    for name in dir(store):
        if name.startswith("_"):
            continue
        attr = getattr(store, name)
        if callable(attr):
            monkeypatch.setattr(db, name, attr)

    monkeypatch.setattr(config, "ENCODER_BACKEND", "fake")
    get_encoder_by_name.cache_clear()
    throttle._FAILURES.clear()
    self_checkin_service._CHALLENGES.clear()
    self_checkin_service._ATTEMPTS.clear()
    yield store
    get_encoder_by_name.cache_clear()
    throttle._FAILURES.clear()
    self_checkin_service._CHALLENGES.clear()
    self_checkin_service._ATTEMPTS.clear()
