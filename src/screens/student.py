import json

import streamlit as st

from src.components.chip import chip
from src.components.dialog_auto_enroll import auto_enroll_dialog
from src.components.dialog_delete_account import delete_account_dialog
from src.components.dialog_delete_face import delete_face_dialog
from src.components.dialog_enroll import enroll_dialog
from src.components.sidebar_nav import sidebar_nav
from src.components.stat_strip import stat_strip
from src.components.subject_row import subject_row
from src.components.visuals import find_asset, render_visual
from src.services.auth_service import login_student, register_student
from src.services.consent_service import grant_consent
from src.services.enrollment_service import (
    check_enrollment_photo,
    enroll_face,
    get_enrollment_status,
)
from src.services.errors import ServiceError
from src.services.face_quality import MAX_PHOTOS, MIN_PHOTOS
from src.services.privacy_service import export_my_data
from src.services.qr_service import parse_checkin
from src.services.self_checkin_service import begin as begin_checkin
from src.services.self_checkin_service import submit as submit_checkin
from src.services.session_service import list_open_for_student
from src.services.shortage_service import student_notices
from src.services.subject_service import leave_subject, list_student_subjects
from src.utils.images import make_thumbnail_bytes, to_rgb_array
from src.utils.session import login, logout
from src.utils.styles import eyebrow, get_tokens, hide_sidebar, page_header, theme_toggle_button


def _set_student_auth_mode(mode: str) -> None:
    st.session_state["student_auth_mode"] = mode


def _render_auth() -> None:
    hide_sidebar(max_width=760)
    if "student_auth_mode" not in st.session_state:
        st.session_state["student_auth_mode"] = "login"

    _, center_col, _ = st.columns([1, 3.6, 1])
    with center_col:
        nav_l, nav_r = st.columns([2.2, 1.3], vertical_alignment="center")
        with nav_l:
            st.button(
                "← Back to home",
                type="tertiary",
                key="student_back_home_btn",
                on_click=logout,
            )
        with nav_r:
            theme_toggle_button(key="student_auth_theme_btn", use_container_width=True)

        pending_code = st.session_state.get("pending_join_code")
        if pending_code:
            st.info(f"Sign in or register to join class {pending_code}.")

        has_img = find_asset("student") is not None
        if st.session_state["student_auth_mode"] == "login":
            if has_img:
                c_img, c_hdr = st.columns([1, 2.5], vertical_alignment="center")
                with c_img:
                    render_visual("student", variant="thumb")
                with c_hdr:
                    page_header("STUDENT LOGIN", "Sign in", "Use your roll number and password.")
            else:
                page_header("STUDENT LOGIN", "Sign in", "Use your roll number and password.")
            with st.form("student_login_form"):
                roll_no = st.text_input("Roll number", placeholder="CS2026-01")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button(
                    "Sign in", type="primary", use_container_width=True
                )
            if submitted:
                try:
                    user = login_student(roll_no, password)
                    login("student", user)
                    if not st.session_state.get("pending_join_code"):
                        st.toast("Signed in")
                    st.rerun()
                except ServiceError as exc:
                    st.error(str(exc))

            st.button(
                "New student? Create an account",
                type="tertiary",
                key="student_to_register",
                on_click=_set_student_auth_mode,
                args=("register",),
            )
        else:
            page_header(
                "CREATE ACCOUNT", "Student registration", "Register with your roll number."
            )
            with st.form("student_register_form"):
                roll_no = st.text_input("Roll number", placeholder="CS2026-01")
                name = st.text_input("Full name", placeholder="Rohan Verma")
                password = st.text_input("Password", type="password")
                confirm = st.text_input("Confirm password", type="password")
                submitted = st.form_submit_button(
                    "Create account", type="primary", use_container_width=True
                )
            if submitted:
                try:
                    user = register_student(roll_no, name, password, confirm)
                    login("student", user)
                    if not st.session_state.get("pending_join_code"):
                        st.toast("Account created")
                    st.rerun()
                except ServiceError as exc:
                    st.error(str(exc))

            st.button(
                "Already registered? Sign in",
                type="tertiary",
                key="student_to_login",
                on_click=_set_student_auth_mode,
                args=("login",),
            )


def _classes_page(student_id: int) -> None:
    page_header("01 / MY CLASSES", "My classes", "Your enrolled subjects and attendance.")
    subjects = list_student_subjects(student_id)
    total_classes = sum(s["total"] for s in subjects)
    total_attended = sum(s["attended"] for s in subjects)
    overall = round(100 * total_attended / total_classes) if total_classes > 0 else 0
    stat_strip([("Classes", len(subjects)), ("Overall attendance", f"{overall}%")])
    st.divider()

    if st.button("Join a class", type="primary", key="student_join_class_btn"):
        enroll_dialog(student_id)

    if not subjects:
        st.caption("You are not enrolled in any classes yet.")
        return

    confirm_id = st.session_state.get("confirm_leave_subject_id")
    notices = student_notices(student_id)
    for subj in subjects:
        sid = subj["subject_id"]
        badges = []
        if subj["total"] > 0 and subj["percent"] < 75:
            badges.append(chip("Low attendance", tone="danger"))
        if subj.get("pending", 0) > 0:
            badges.append(chip(f"{subj['pending']} under review", tone="neutral"))

        def _actions(subject_id=sid, subject_name=subj["name"]) -> None:
            if confirm_id == subject_id:
                c1, c2 = st.columns(2)
                with c1:
                    if st.button(
                        "Confirm", key=f"leave_yes_{subject_id}", use_container_width=True
                    ):
                        leave_subject(student_id, subject_id)
                        st.session_state.pop("confirm_leave_subject_id", None)
                        st.toast(f"Left {subject_name}")
                        st.rerun()
                with c2:
                    if st.button("Cancel", key=f"leave_no_{subject_id}", use_container_width=True):
                        st.session_state.pop("confirm_leave_subject_id", None)
                        st.rerun()
            else:
                if st.button("Unenroll", key=f"leave_ask_{subject_id}", use_container_width=True):
                    st.session_state["confirm_leave_subject_id"] = subject_id
                    st.rerun()

        subject_row(
            name=subj["name"],
            code=subj["subject_code"],
            stats=[f"{subj['attended']} / {subj['total']} ({subj['percent']}%)"],
            progress=subj["percent"] / 100,
            badges_html=badges,
            render_actions=_actions,
            key=f"student_subj_row_{sid}",
        )
        notice = notices.get(sid)
        if notice:
            if notice["status"] == "Shortage":
                st.warning(
                    f"You are at {notice['percent']:.0f}%. Attend the next "
                    f"{notice['needed']} class(es) in a row to reach {notice['limit']}%."
                )
            else:
                st.info(
                    f"You are at {notice['percent']:.0f}%, close to the {notice['limit']}% minimum."
                )


def _clear_enroll_capture() -> None:
    for key in ("enroll_vecs", "enroll_thumbs", "enroll_cam_step", "reenroll_mode"):
        st.session_state.pop(key, None)


def _consent_step(student_id: int) -> None:
    with st.container(border=True):
        render_visual("face_enroll", variant="banner")
        st.subheader("Before you enroll your face")
        st.write(
            "Presently uses a numerical face template to mark your classroom attendance "
            "when your teacher runs attendance."
        )
        st.markdown(
            "- **Stored:** one 512-number face template and the time you gave consent.\n"
            "- **Never stored:** your camera photos are discarded right after processing.\n"
            "- **Your control:** you can delete your face data at any time from this page."
        )
        agreed = st.checkbox(
            "I agree to store my face template for attendance",
            key="consent_checkbox",
        )
        if st.button(
            "Give consent",
            type="primary",
            disabled=not agreed,
            key="give_consent_btn",
        ):
            updated = grant_consent(student_id)
            st.session_state["user"] = updated
            st.toast("Consent recorded")
            st.rerun()


def _capture_step(student_id: int, is_reenroll: bool) -> None:
    vecs = st.session_state.setdefault("enroll_vecs", [])
    thumbs = st.session_state.setdefault("enroll_thumbs", [])
    step = st.session_state.setdefault("enroll_cam_step", 0)

    current_num = min(len(vecs) + 1, MAX_PHOTOS)
    eyebrow(f"PHOTO {current_num} / {MAX_PHOTOS} (NEED AT LEAST {MIN_PHOTOS})")

    if len(vecs) < MAX_PHOTOS:
        photo = st.camera_input(
            "Look directly at the camera in even light",
            key=f"enroll_camera_{step}",
        )
        if photo is not None:
            try:
                rgb = to_rgb_array(photo)
                vec = check_enrollment_photo(student_id, rgb)
                vecs.append(vec)
                thumbs.append(make_thumbnail_bytes(rgb))
                st.session_state["enroll_cam_step"] = step + 1
                st.toast(f"Photo {len(vecs)} accepted")
                st.rerun()
            except ServiceError as exc:
                st.error(str(exc))

    if thumbs:
        cols = st.columns(len(thumbs))
        for idx, (col, thumb) in enumerate(zip(cols, thumbs), start=1):
            with col:
                st.image(thumb, caption=f"#{idx}", width=96)

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button(
            "Save profile",
            type="primary",
            disabled=len(vecs) < MIN_PHOTOS,
            use_container_width=True,
            key="enroll_save_btn",
        ):
            try:
                enroll_face(student_id, vecs)
                _clear_enroll_capture()
                st.toast("Face profile saved")
                st.rerun()
            except ServiceError as exc:
                st.error(str(exc))
    with c2:
        if st.button("Start over", use_container_width=True, key="enroll_reset_btn"):
            st.session_state["enroll_vecs"] = []
            st.session_state["enroll_thumbs"] = []
            st.session_state["enroll_cam_step"] = step + 1
            st.rerun()
    with c3:
        if is_reenroll and st.button("Cancel", use_container_width=True, key="enroll_cancel_btn"):
            _clear_enroll_capture()
            st.rerun()


def _face_profile_page(student_id: int) -> None:
    page_header("03 / FACE PROFILE", "Face profile", "Enroll 3 to 5 photos for attendance.")
    status = get_enrollment_status(student_id)

    if status["enrolled"]:
        st.markdown(chip("Enrolled", tone="success"), unsafe_allow_html=True)
    else:
        st.markdown(chip("Not enrolled", tone="neutral"), unsafe_allow_html=True)

    st.divider()

    if not status["consent_at"]:
        _consent_step(student_id)
        return

    is_reenroll = bool(st.session_state.get("reenroll_mode"))
    if not status["enrolled"] or is_reenroll:
        _capture_step(student_id, is_reenroll)
        return

    st.write("Your face profile is active and ready for classroom attendance.")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Re-enroll", use_container_width=True, key="start_reenroll_btn"):
            st.session_state["reenroll_mode"] = True
            st.rerun()
    with c2:
        if st.button("Delete my face data", use_container_width=True, key="open_delete_face_btn"):
            delete_face_dialog(student_id)


def _clear_checkin_state() -> None:
    st.session_state.pop("checkin_state", None)
    st.session_state["checkin_step"] = st.session_state.get("checkin_step", 0) + 1


def _checkin_page(student_id: int) -> None:
    page_header(
        "02 / CHECK IN",
        "Self check-in",
        "Verify your face and complete the liveness check.",
    )

    last_result = st.session_state.get("checkin_result")
    if last_result:
        st.markdown(
            chip("Checked in", tone="success")
            + ' <span style="font-family: \'JetBrains Mono\', monospace; font-size: 0.92rem; '
            + f'color: {get_tokens()["muted"]}; margin-left: 0.5rem;">'
            + f'CONF {last_result["confidence"]:.2f}</span>',
            unsafe_allow_html=True,
        )
        if st.button("Done", key="ci_done_btn"):
            st.session_state.pop("checkin_result", None)
            st.rerun()
        return

    active = st.session_state.get("checkin_state")
    if not active:
        pending_qr = st.session_state.pop("pending_checkin", None)
        if pending_qr:
            parsed = parse_checkin(pending_qr)
            if not parsed:
                st.error("Invalid check-in QR link.")
            else:
                sess_id, token = parsed
                try:
                    challenge = begin_checkin(student_id, sess_id, token)
                    st.session_state["checkin_state"] = {
                        "session_id": sess_id,
                        "challenge": challenge,
                    }
                    st.rerun()
                except ServiceError as exc:
                    st.error(str(exc))

        sessions = list_open_for_student(student_id)
        if not sessions:
            st.caption("No live class sessions open right now.")
            return

        st.info("Scan the QR code on the board to start check-in.")
        for sess in sessions:
            sid = sess["session_id"]
            subject_row(
                name=sess["subject_name"],
                code=sess["subject_code"],
                stats=[f"DATE {sess['attendance_date']}"],
                badges_html=[chip("OPEN", tone="success")],
                key=f"ci_sess_row_{sid}",
            )
        return

    challenge = active["challenge"]
    step = st.session_state.get("checkin_step", 0)
    instruction = (
        "TURN YOUR HEAD LEFT" if challenge["kind"] == "turn_left" else "TURN YOUR HEAD RIGHT"
    )

    eyebrow("STEP 1 / 3 · NEUTRAL PHOTO")
    neutral_file = st.camera_input(
        "Look straight at the camera", key=f"ci_neutral_{step}"
    )

    st.divider()
    eyebrow("STEP 2 / 3 · LIVENESS ACTION (60 SECONDS)")
    st.markdown(
        '<h2 style="font-weight: 300; letter-spacing: -0.02em; '
        f'margin: 0.25rem 0 0.5rem 0;">{instruction}</h2>',
        unsafe_allow_html=True,
    )
    st.caption("Complete within 60 seconds of starting check-in.")
    action_file = st.camera_input(
        f"Capture while turning ({instruction.lower()})", key=f"ci_action_{step}"
    )

    st.divider()
    eyebrow("STEP 3 / 3 · SUBMIT")
    c1, c2 = st.columns(2)
    with c1:
        if st.button(
            "Submit check-in",
            type="primary",
            disabled=neutral_file is None or action_file is None,
            use_container_width=True,
            key="ci_submit_btn",
        ):
            try:
                neutral_rgb = to_rgb_array(neutral_file)
                action_rgb = to_rgb_array(action_file)
                res = submit_checkin(
                    student_id,
                    active["session_id"],
                    challenge,
                    neutral_rgb,
                    action_rgb,
                )
                _clear_checkin_state()
                st.session_state["checkin_result"] = res
                st.toast("Checked in")
                st.rerun()
            except ServiceError as exc:
                _clear_checkin_state()
                st.error(str(exc))
    with c2:
        if st.button("Cancel", use_container_width=True, key="ci_cancel_btn"):
            _clear_checkin_state()
            st.rerun()


def _privacy_page(user: dict) -> None:
    student_id = user["student_id"]
    page_header(
        "04 / PRIVACY",
        "Privacy and data",
        "See what Presently keeps and control your data.",
    )
    status = get_enrollment_status(student_id)
    consent_label = (
        str(status["consent_at"])[:19].replace("T", " ") if status["consent_at"] else "Not given"
    )
    face_label = "Enrolled" if status["enrolled"] else "Not enrolled"

    stat_strip([("Consent", consent_label), ("Face profile", face_label)])
    st.divider()

    with st.container(border=True):
        st.write("What Presently stores:")
        st.markdown(
            "- Account details (roll number, name, and salted bcrypt password hash)\n"
            "- One 512-number face template (only after you give consent)\n"
            "- Subject enrollments and attendance records (date, status, method)\n\n"
            "Raw camera photos are processed in memory and never saved to disk or the database."
        )

    c1, c2, c3 = st.columns(3)
    with c1:
        data_json = json.dumps(export_my_data(student_id), indent=2)
        st.download_button(
            "Download my data",
            data=data_json,
            file_name=f"presently_{user['roll_no']}_data.json",
            mime="application/json",
            use_container_width=True,
            key="priv_download_btn",
        )
    with c2:
        if st.button("Manage face data", use_container_width=True, key="priv_face_link_btn"):
            st.session_state["student_page"] = "Face profile"
            st.rerun()
    with c3:
        if st.button("Delete my account", use_container_width=True, key="priv_delete_acct_btn"):
            delete_account_dialog(student_id)


def student_screen() -> None:
    """Render student auth when logged out, or the student dashboard when signed in."""
    user = st.session_state.get("user")
    if not user:
        _render_auth()
        return

    if st.session_state.get("pending_checkin"):
        st.session_state["student_page"] = "Check in"

    page = sidebar_nav(
        ["My classes", "Check in", "Face profile", "Privacy"],
        "student_page",
        user["name"],
    )

    pending_code = st.session_state.get("pending_join_code")
    if pending_code:
        auto_enroll_dialog(user["student_id"], pending_code)

    if page == "Check in":
        _checkin_page(user["student_id"])
    elif page == "Face profile":
        _face_profile_page(user["student_id"])
    elif page == "Privacy":
        _privacy_page(user)
    else:
        _classes_page(user["student_id"])
