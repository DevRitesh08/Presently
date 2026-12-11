from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.services import auth_service, consent_service, enrollment_service, privacy_service
from src.services.errors import ServiceError
from src.services.face_encoder.fake_encoder import make_unit_vector

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def test_end_to_end_teacher_subject_and_student_join(fake_db):
    at = AppTest.from_file(APP_PATH).run(timeout=30)
    assert not at.exception
    assert at.session_state["theme"] == "dark"

    at.button(key="home_theme_btn").click().run(timeout=30)
    assert at.session_state["theme"] == "light"
    at.button(key="home_theme_btn").click().run(timeout=30)
    assert at.session_state["theme"] == "dark"

    # Continue as Teacher -> switch to Register -> create account -> create subject.
    at.button(key="home_teacher_btn").click().run(timeout=30)
    at.button(key="teacher_to_register").click().run(timeout=30)
    at.text_input[0].set_value("prof_rao")
    at.text_input[1].set_value("Dr. Rao")
    at.text_input[2].set_value("pass12345")
    at.text_input[3].set_value("pass12345")
    next(b for b in at.button if b.label == "Create account").click().run(timeout=30)
    assert not at.exception
    assert at.session_state["role"] == "teacher"
    assert at.session_state["user"]["username"] == "prof_rao"

    # Log out clears user and role.
    at.sidebar.button(key="teacher_page_logout_btn").click().run(timeout=30)
    assert at.session_state["role"] is None
    assert at.session_state["user"] is None

    # Create a subject via service (simulating teacher creation) then join as student via deep link.
    teacher = fake_db.get_teacher_by_username("prof_rao")
    subj = fake_db.create_subject("CS101", "Intro CS", "JOIN42", teacher["teacher_id"])
    assert subj["join_code"] == "JOIN42"

    at.query_params["join-code"] = "JOIN42"
    at.run(timeout=30)
    assert at.session_state["role"] == "student"
    assert at.session_state["pending_join_code"] == "JOIN42"

    at.button(key="student_to_register").click().run(timeout=30)
    at.text_input[0].set_value("CS2026-01")
    at.text_input[1].set_value("Asha")
    at.text_input[2].set_value("pass12345")
    at.text_input[3].set_value("pass12345")
    next(b for b in at.button if b.label == "Create account").click().run(timeout=30)
    assert not at.exception
    assert at.session_state["user"]["roll_no"] == "CS2026-01"

    # Consent & enrollment state checks via services, then verify Privacy delete blocks re-login.
    stud_id = at.session_state["user"]["student_id"]
    consent_service.grant_consent(stud_id)
    v = make_unit_vector(5)
    enrollment_service.enroll_face(stud_id, [v, v, v])
    assert enrollment_service.get_enrollment_status(stud_id)["enrolled"] is True

    consent_service.delete_face_data(stud_id)
    assert enrollment_service.get_enrollment_status(stud_id)["enrolled"] is False

    # Part E: export JSON contains student roll_no; account delete blocks re-login.
    exported = privacy_service.export_my_data(stud_id)
    assert exported["roll_no"] == "CS2026-01"
    privacy_service.delete_account(stud_id, "pass12345")
    try:
        auth_service.login_student("CS2026-01", "pass12345")
    except ServiceError:
        pass
    else:
        raise AssertionError("Deleted student should not be able to log in")
