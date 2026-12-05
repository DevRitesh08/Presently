import re

import bcrypt

from src.database import db
from src.services import throttle
from src.services.errors import ServiceError

_USERNAME_RE = re.compile(r"^[a-z0-9_.]{3,30}$")
_ROLL_NO_RE = re.compile(r"^[A-Z0-9-]{3,20}$")


def _validate_password_bounds(password: str) -> bytes:
    if not isinstance(password, str) or len(password) < 8:
        raise ServiceError("Password must be at least 8 characters")
    raw = password.encode("utf-8")
    if len(raw) > 72:
        raise ServiceError("Password must be 72 bytes or fewer")
    return raw


def hash_password(password: str, rounds: int = 12) -> str:
    """Hash a password with bcrypt after checking length limits."""
    raw = _validate_password_bounds(password)
    return bcrypt.hashpw(raw, bcrypt.gensalt(rounds=rounds)).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    """Check a plaintext password against a stored bcrypt hash."""
    raw = _validate_password_bounds(password)
    return bcrypt.checkpw(raw, hashed.encode("utf-8"))


def _clean_user(user: dict) -> dict:
    return {k: v for k, v in user.items() if k not in {"password_hash", "face_embedding"}}


def _validate_name(name: str) -> str:
    cleaned = name.strip()
    if not (2 <= len(cleaned) <= 60):
        raise ServiceError("Name must be 2 to 60 characters")
    return cleaned


def register_teacher(
    username: str, name: str, password: str, confirm: str, rounds: int = 12
) -> dict:
    """Create a teacher account and return it without password_hash."""
    cleaned_username = username.strip().lower()
    if not _USERNAME_RE.match(cleaned_username):
        raise ServiceError("Username must be 3 to 30 characters (a-z, 0-9, _, .)")
    cleaned_name = _validate_name(name)
    if password != confirm:
        raise ServiceError("Passwords do not match")

    hashed = hash_password(password, rounds=rounds)
    try:
        teacher = db.create_teacher(cleaned_username, hashed, cleaned_name)
    except db.DuplicateError as exc:
        raise ServiceError("That username is taken") from exc
    return _clean_user(teacher)


def login_teacher(username: str, password: str) -> dict:
    """Authenticate a teacher by username and return the user without password_hash."""
    cleaned_username = username.strip().lower()
    key = ("teacher", cleaned_username or "_")
    throttle.check_allowed(key)

    teacher = db.get_teacher_by_username(cleaned_username) if cleaned_username else None
    try:
        ok = bool(teacher) and verify_password(password, teacher["password_hash"])
    except ServiceError:
        ok = False
    if not ok:
        throttle.record_failure(key)
        raise ServiceError("Invalid username or password")
    throttle.reset(key)
    return _clean_user(teacher)


def register_student(
    roll_no: str, name: str, password: str, confirm: str, rounds: int = 12
) -> dict:
    """Create a student account and return it without password_hash."""
    cleaned_roll = roll_no.strip().upper()
    if not _ROLL_NO_RE.match(cleaned_roll):
        raise ServiceError("Roll number must be 3 to 20 characters (letters, digits, -)")
    cleaned_name = _validate_name(name)
    if password != confirm:
        raise ServiceError("Passwords do not match")

    hashed = hash_password(password, rounds=rounds)
    try:
        student = db.create_student(cleaned_roll, cleaned_name, hashed)
    except db.DuplicateError as exc:
        raise ServiceError("That roll number is already registered") from exc
    return _clean_user(student)


def login_student(roll_no: str, password: str) -> dict:
    """Authenticate a student by roll number and return the user without password_hash."""
    cleaned_roll = roll_no.strip().upper()
    key = ("student", cleaned_roll or "_")
    throttle.check_allowed(key)

    student = db.get_student_by_roll_no(cleaned_roll) if cleaned_roll else None
    stored_hash = student.get("password_hash") if student else None
    try:
        ok = bool(stored_hash) and verify_password(password, stored_hash)
    except ServiceError:
        ok = False
    if not ok:
        throttle.record_failure(key)
        raise ServiceError("Invalid roll number or password")
    throttle.reset(key)
    return _clean_user(student)
