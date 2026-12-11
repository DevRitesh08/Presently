import html
import io
import json
from datetime import datetime

import altair as alt
import pandas as pd
import segno
import streamlit as st

from src.components.chip import chip
from src.components.dialog_create_subject import create_subject_dialog
from src.components.dialog_share_subject import share_subject_dialog
from src.components.sidebar_nav import sidebar_nav
from src.components.stat_strip import stat_strip
from src.components.subject_row import subject_row
from src.components.visuals import find_asset, render_visual
from src.services.analytics_service import (
    attendance_trend,
    confidence_summary,
    low_attendance,
    method_split,
    student_bands,
)
from src.services.attendance_service import (
    MAX_FILE_BYTES,
    MAX_PHOTOS,
    analyze_photos,
    existing_attendance,
    save_attendance,
)
from src.services.auth_service import login_teacher, register_teacher
from src.services.enrollment_service import count_subject_faces
from src.services.errors import ServiceError
from src.services.evaluation_service import available_encoders, list_datasets, run_evaluation
from src.services.qr_service import checkin_link, make_token
from src.services.records_service import date_detail, list_subject_dates, to_csv
from src.services.review_service import list_pending, pending_count, resolve
from src.services.session_service import (
    close_session,
    get_live_session,
    list_checkins,
    open_session,
)
from src.services.shortage_service import subject_shortage
from src.services.shortage_service import to_csv as shortage_to_csv
from src.services.subject_service import list_subject_records, list_teacher_subjects
from src.utils import config
from src.utils.annotate import draw_boxes
from src.utils.images import make_thumbnail_bytes, to_rgb_array
from src.utils.session import login, logout
from src.utils.styles import eyebrow, get_tokens, hide_sidebar, page_header, theme_toggle_button
from src.utils.timeutil import now_ist, today_ist

_STATUS_LABEL = {
    "present": "Present",
    "pending_review": "Review",
    "absent": "Absent",
}
_LABEL_STATUS = {v: k for k, v in _STATUS_LABEL.items()}
_STATUS_TONE = {
    "present": ("Present", "success"),
    "pending_review": ("Pending review", "neutral"),
    "absent": ("Absent", "danger"),
}


def _set_teacher_auth_mode(mode: str) -> None:
    st.session_state["teacher_auth_mode"] = mode


def _render_auth() -> None:
    hide_sidebar(max_width=760)
    if "teacher_auth_mode" not in st.session_state:
        st.session_state["teacher_auth_mode"] = "login"

    _, center_col, _ = st.columns([1, 3.6, 1])
    with center_col:
        nav_l, nav_r = st.columns([2.2, 1.3], vertical_alignment="center")
        with nav_l:
            st.button(
                "← Back to home",
                type="tertiary",
                key="teacher_back_home_btn",
                on_click=logout,
            )
        with nav_r:
            theme_toggle_button(key="teacher_auth_theme_btn", use_container_width=True)

        has_img = find_asset("teacher") is not None
        if st.session_state["teacher_auth_mode"] == "login":
            if has_img:
                c_img, c_hdr = st.columns([1, 2.5], vertical_alignment="center")
                with c_img:
                    render_visual("teacher", variant="thumb")
                with c_hdr:
                    page_header("TEACHER LOGIN", "Sign in", "Use your username and password.")
            else:
                page_header("TEACHER LOGIN", "Sign in", "Use your username and password.")
            with st.form("teacher_login_form"):
                username = st.text_input("Username", placeholder="prof_rao")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button(
                    "Sign in", type="primary", use_container_width=True
                )
            if submitted:
                try:
                    user = login_teacher(username, password)
                    login("teacher", user)
                    st.toast("Signed in")
                    st.rerun()
                except ServiceError as exc:
                    st.error(str(exc))

            st.button(
                "New teacher? Create an account",
                type="tertiary",
                key="teacher_to_register",
                on_click=_set_teacher_auth_mode,
                args=("register",),
            )
        else:
            page_header("CREATE ACCOUNT", "Teacher registration", "Set up your faculty account.")
            with st.form("teacher_register_form"):
                username = st.text_input("Username", placeholder="prof_rao")
                name = st.text_input("Full name", placeholder="Dr. Asha Rao")
                password = st.text_input("Password", type="password")
                confirm = st.text_input("Confirm password", type="password")
                submitted = st.form_submit_button(
                    "Create account", type="primary", use_container_width=True
                )
            if submitted:
                try:
                    user = register_teacher(username, name, password, confirm)
                    login("teacher", user)
                    st.toast("Account created")
                    st.rerun()
                except ServiceError as exc:
                    st.error(str(exc))

            st.button(
                "Already registered? Sign in",
                type="tertiary",
                key="teacher_to_login",
                on_click=_set_teacher_auth_mode,
                args=("login",),
            )


def _subjects_page(teacher_id: int) -> None:
    page_header("01 / SUBJECTS", "Subjects", "Manage your classes and share join codes.")
    subjects = list_teacher_subjects(teacher_id)
    face_counts = {s["subject_id"]: count_subject_faces(s["subject_id"]) for s in subjects}
    total_students = sum(s["student_count"] for s in subjects)
    total_classes = sum(s["class_count"] for s in subjects)
    total_faces = sum(fc[0] for fc in face_counts.values())
    stat_strip(
        [
            ("Subjects", len(subjects)),
            ("Students", total_students),
            ("Faces enrolled", total_faces),
            ("Classes held", total_classes),
        ]
    )
    st.divider()

    if st.button("New subject", type="primary", key="new_subject_btn"):
        create_subject_dialog(teacher_id)

    if not subjects:
        st.caption("No subjects yet. Create one to get started.")
        return

    for subj in subjects:
        sid = subj["subject_id"]
        enrolled_faces, total_in_class = face_counts[sid]

        def _share_action(s=subj, subject_id=sid) -> None:
            if st.button("Share", key=f"share_subj_{subject_id}", use_container_width=True):
                share_subject_dialog(s["name"], s["join_code"])

        subject_row(
            name=subj["name"],
            code=subj["subject_code"],
            stats=[
                f"JOIN {subj['join_code']}",
                f"STUDENTS {subj['student_count']} · CLASSES {subj['class_count']}",
                f"FACES {enrolled_faces} / {total_in_class}",
            ],
            render_actions=_share_action,
            key=f"teacher_subj_row_{sid}",
        )


def _clear_attn_run() -> None:
    st.session_state.pop("attn_run", None)
    st.session_state["attn_input_step"] = st.session_state.get("attn_input_step", 0) + 1


def _render_attn_results(teacher_id: int, run: dict) -> None:
    rows = run["rows"]
    updated_rows = []
    counts = {"present": 0, "pending_review": 0, "absent": 0}

    for row in rows:
        sid = row["student_id"]
        choice = st.session_state.get(f"attn_override_{sid}")
        status = _LABEL_STATUS.get(choice, row["status"]) if choice else row["status"]
        method = "manual" if status != row["original_status"] else row["method"]
        counts[status] += 1
        updated_rows.append({**row, "status": status, "method": method})

    stat_strip(
        [
            ("Present", counts["present"]),
            ("Review", counts["pending_review"]),
            ("Absent", counts["absent"]),
            ("Unmatched faces", run["faces_unmatched"]),
        ]
    )
    st.divider()

    if run["faces_ignored"] > 0:
        st.caption(f"Ignored {run['faces_ignored']} small or low-confidence detection(s).")
    if run["faces_unmatched"] > 0:
        st.info(f"{run['faces_unmatched']} face(s) did not match anyone in this class.")

    no_face_count = sum(1 for r in rows if not r["has_face_enrolled"])
    if no_face_count > 0:
        st.info(
            f"{no_face_count} enrolled student(s) have no face profile yet. "
            "Mark them manually below."
        )

    previews = run.get("previews") or []
    if previews:
        cols = st.columns(min(len(previews), 2))
        for idx, png in enumerate(previews):
            with cols[idx % len(cols)]:
                st.image(png, caption=f"Photo {idx + 1}", use_container_width=True)

    if existing_attendance(teacher_id, run["subject_id"], run["attendance_date"]):
        st.warning("Attendance for this date already exists. Saving will replace it.")

    for row in updated_rows:
        sid = row["student_id"]
        label_text, tone = _STATUS_TONE[row["status"]]
        conf_text = f"{row['confidence']:.2f}" if row["confidence"] is not None else "--"
        with st.container(border=True, key=f"attn_row_{sid}"):
            c1, c2, c3 = st.columns([2.8, 2, 3.2], vertical_alignment="center")
            with c1:
                st.markdown(
                    '<div style="font-size: 1.04rem; font-weight: 500;">'
                    f'{html.escape(row["name"])}</div>'
                    '<div style="font-family: \'JetBrains Mono\', monospace; '
                    f'font-size: 0.88rem; color: {get_tokens()["muted"]};">'
                    f'{html.escape(row["roll_no"])}</div>',
                    unsafe_allow_html=True,
                )
            with c2:
                badges = [chip(label_text, tone=tone)]
                if not row["has_face_enrolled"]:
                    badges.append(chip("No face enrolled", tone="neutral"))
                st.markdown(
                    " ".join(badges)
                    + '<div style="font-family: \'JetBrains Mono\', monospace; '
                    f'font-size: 0.86rem; color: {get_tokens()["muted"]}; margin-top: 0.3rem;">'
                    f'CONF {conf_text}</div>',
                    unsafe_allow_html=True,
                )
            with c3:
                st.segmented_control(
                    "Status",
                    options=["Present", "Review", "Absent"],
                    default=_STATUS_LABEL[row["status"]],
                    label_visibility="collapsed",
                    key=f"attn_override_{sid}",
                )

    c_save, c_discard = st.columns(2)
    with c_save:
        if st.button(
            "Save attendance", type="primary", use_container_width=True, key="attn_save_btn"
        ):
            try:
                saved = save_attendance(
                    teacher_id, run["subject_id"], run["attendance_date"], updated_rows
                )
                for row in updated_rows:
                    st.session_state.pop(f"attn_override_{row['student_id']}", None)
                _clear_attn_run()
                st.toast(
                    f"Saved: {saved['present']} present, "
                    f"{saved['pending_review']} review, {saved['absent']} absent"
                )
                st.rerun()
            except ServiceError as exc:
                st.error(str(exc))
    with c_discard:
        if st.button("Discard", use_container_width=True, key="attn_discard_btn"):
            for row in updated_rows:
                st.session_state.pop(f"attn_override_{row['student_id']}", None)
            _clear_attn_run()
            st.rerun()


def _take_attendance_page(teacher_id: int) -> None:
    page_header(
        "02 / TAKE ATTENDANCE",
        "Take attendance",
        "Match classroom photos against enrolled faces.",
    )
    subjects = list_teacher_subjects(teacher_id)
    if not subjects:
        st.caption("Create a subject first before taking attendance.")
        return

    run = st.session_state.get("attn_run")
    if run:
        _render_attn_results(teacher_id, run)
        return

    options = {f"{s['name']} ({s['subject_code']})": s["subject_id"] for s in subjects}
    c1, c2, c3 = st.columns([3, 2, 2])
    with c1:
        selected_label = st.selectbox("Subject", options=list(options.keys()), key="attn_subj_sel")
    with c2:
        attn_date = st.date_input(
            "Date", value=today_ist(), max_value=today_ist(), key="attn_date_input"
        )
    with c3:
        source = st.segmented_control(
            "Photo source", options=["Upload", "Camera"], default="Upload", key="attn_src_toggle"
        )

    step = st.session_state.get("attn_input_step", 0)
    files = []
    if source == "Camera":
        cam = st.camera_input("Capture classroom photo", key=f"attn_cam_{step}")
        if cam is not None:
            files = [cam]
    else:
        uploaded = st.file_uploader(
            f"Upload up to {MAX_PHOTOS} photos (jpg or png, max 10 MB each)",
            type=["jpg", "jpeg", "png"],
            accept_multiple_files=True,
            key=f"attn_upload_{step}",
        )
        files = list(uploaded or [])

    if len(files) > MAX_PHOTOS:
        st.error(f"Select at most {MAX_PHOTOS} photos.")
        files = []

    oversized = [f.name for f in files if getattr(f, "size", 0) > MAX_FILE_BYTES]
    if oversized:
        st.error(f"File(s) exceed 10 MB limit: {', '.join(oversized)}")
        files = []

    if files:
        cols = st.columns(len(files))
        for idx, (col, f) in enumerate(zip(cols, files), start=1):
            with col:
                rgb_thumb = to_rgb_array(f, max_side=256)
                st.image(make_thumbnail_bytes(rgb_thumb), caption=f"#{idx}", width=96)
                if hasattr(f, "seek"):
                    f.seek(0)

    c_go, c_clear = st.columns(2)
    with c_go:
        if st.button(
            "Analyze",
            type="primary",
            disabled=not files,
            use_container_width=True,
            key="attn_analyze_btn",
        ):
            try:
                subject_id = options[selected_label]
                images = []
                for f in files:
                    if hasattr(f, "seek"):
                        f.seek(0)
                    images.append(to_rgb_array(f, max_side=2560))

                with st.spinner("Analyzing faces..."):
                    result = analyze_photos(teacher_id, subject_id, images)
                previews = [
                    draw_boxes(
                        img,
                        [b for b in result["boxes"] if b["photo_index"] == p_idx],
                    )
                    for p_idx, img in enumerate(images)
                ]
                st.session_state["attn_run"] = {
                    "subject_id": subject_id,
                    "attendance_date": attn_date,
                    "rows": result["rows"],
                    "faces_total": result["faces_total"],
                    "faces_ignored": result["faces_ignored"],
                    "faces_unmatched": result["faces_unmatched"],
                    "previews": previews,
                }
                st.rerun()
            except ServiceError as exc:
                st.error(str(exc))
    with c_clear:
        if st.button("Clear photos", use_container_width=True, key="attn_clear_btn"):
            _clear_attn_run()
            st.rerun()


def _live_session_page(teacher_id: int) -> None:
    page_header("03 / LIVE SESSION", "Live session", "Open a timed self check-in window.")
    subjects = list_teacher_subjects(teacher_id)
    if not subjects:
        st.caption("Create a subject first before opening a live session.")
        return

    options = {f"{s['name']} ({s['subject_code']})": s["subject_id"] for s in subjects}
    c1, c2, c3 = st.columns([3, 2, 2], vertical_alignment="bottom")
    with c1:
        selected_label = st.selectbox("Subject", options=list(options.keys()), key="live_subj_sel")
    with c2:
        minutes = st.number_input(
            "Minutes open", min_value=1, max_value=60, value=10, key="live_mins"
        )
    with c3:
        if st.button("Open session", type="primary", use_container_width=True, key="live_open_btn"):
            try:
                open_session(teacher_id, options[selected_label], int(minutes))
                st.toast("Live session opened")
                st.rerun()
            except ServiceError as exc:
                st.error(str(exc))

    subject_id = options[selected_label]
    live = get_live_session(teacher_id, subject_id)
    st.divider()
    if not live:
        st.caption("No live session open for this subject.")
        return

    closes_dt = datetime.fromisoformat(str(live["closes_at"]).replace("Z", "+00:00"))
    remaining_secs = max(0, int((closes_dt - now_ist()).total_seconds()))
    mins_left, secs_left = divmod(remaining_secs, 60)

    head_left, head_right = st.columns([3, 1], vertical_alignment="center")
    with head_left:
        st.markdown(
            chip("OPEN", tone="success")
            + ' <span style="font-family: \'JetBrains Mono\', monospace; font-size: 0.92rem; '
            + f'color: {get_tokens()["muted"]}; margin-left: 0.5rem;">'
            + f'TIME LEFT {mins_left:02d}:{secs_left:02d}</span>',
            unsafe_allow_html=True,
        )
    with head_right:
        if st.button("Close session", use_container_width=True, key="live_close_btn"):
            close_session(teacher_id, live["session_id"])
            st.toast("Session closed")
            st.rerun()

    @st.fragment(run_every=5)
    def _live_panel() -> None:
        now_ts = now_ist().timestamp()
        token = make_token(live["qr_secret"], now_ts)
        link = checkin_link(config.APP_DOMAIN, live["session_id"], token)
        secs_in_window = 30 - int(now_ts % 30)

        qr = segno.make(link)
        buf = io.BytesIO()
        qr.save(buf, kind="png", scale=7, border=2)

        q_col, info_col = st.columns([1.8, 3.2], vertical_alignment="center")
        with q_col:
            st.image(buf.getvalue(), caption="Scan to check in", use_container_width=True)
        with info_col:
            eyebrow(f"QR REFRESH IN {secs_in_window}S")
            st.progress(secs_in_window / 30.0)
            st.code(link, language="text", wrap_lines=True)

        st.divider()
        checkins = list_checkins(teacher_id, live["session_id"])
        eyebrow(f"CHECKED IN ({len(checkins)})")
        if not checkins:
            st.caption("Waiting for students to check in.")
            return
        for row in checkins:
            conf = f"{row['confidence']:.2f}" if row["confidence"] is not None else "--"
            marked = str(row.get("marked_at", ""))[:19].replace("T", " ")
            with st.container(border=True, key=f"live_ci_{row['student_id']}"):
                r1, r2, r3 = st.columns([3, 2, 2], vertical_alignment="center")
                with r1:
                    st.markdown(
                        '<div style="font-size: 1.04rem; font-weight: 500;">'
                        f'{html.escape(row["name"])}</div>'
                        '<div style="font-family: \'JetBrains Mono\', monospace; '
                        f'font-size: 0.88rem; color: {get_tokens()["muted"]};">'
                        f'{html.escape(row["roll_no"])}</div>',
                        unsafe_allow_html=True,
                    )
                with r2:
                    st.markdown(chip("Checked in", tone="success"), unsafe_allow_html=True)
                with r3:
                    st.markdown(
                        '<div style="font-family: \'JetBrains Mono\', monospace; '
                        f'font-size: 0.88rem; color: {get_tokens()["muted"]};">'
                        f'{html.escape(marked)} · {conf}</div>',
                        unsafe_allow_html=True,
                    )

    _live_panel()


def _review_page(teacher_id: int) -> None:
    page_header("04 / REVIEW", "Review queue", "Approve or reject uncertain matches.")
    items = list_pending(teacher_id)
    stat_strip([("Waiting review", len(items))])
    st.divider()

    if not items:
        st.caption("Nothing waiting for review.")
        return

    current_group = None
    for item in items:
        group = (item["attendance_date"], item["subject_name"])
        if group != current_group:
            current_group = group
            eyebrow(f"{item['attendance_date']} · {item['subject_name']}")

        log_id = item["id"]
        conf_text = f"{item['confidence']:.2f}" if item["confidence"] is not None else "--"
        with st.container(border=True, key=f"review_row_{log_id}"):
            c1, c2, c3 = st.columns([3, 2, 2.6], vertical_alignment="center")
            with c1:
                st.markdown(
                    '<div style="font-size: 1.04rem; font-weight: 500;">'
                    f'{html.escape(item["student_name"])}</div>'
                    '<div style="font-family: \'JetBrains Mono\', monospace; '
                    f'font-size: 0.88rem; color: {get_tokens()["muted"]};">'
                    f'{html.escape(item["roll_no"])}</div>',
                    unsafe_allow_html=True,
                )
            with c2:
                st.markdown(
                    chip("Pending review", tone="neutral")
                    + ' <span style="font-family: \'JetBrains Mono\', monospace; '
                    + f'font-size: 0.88rem; color: {get_tokens()["muted"]}; '
                    + f'margin-left: 0.4rem;">{conf_text}</span>',
                    unsafe_allow_html=True,
                )
            with c3:
                b1, b2 = st.columns(2)
                with b1:
                    if st.button("Approve", key=f"rev_ok_{log_id}", use_container_width=True):
                        resolve(teacher_id, log_id, True)
                        st.toast("Marked present")
                        st.rerun()
                with b2:
                    if st.button("Reject", key=f"rev_no_{log_id}", use_container_width=True):
                        resolve(teacher_id, log_id, False)
                        st.toast("Marked absent")
                        st.rerun()


def _records_page(teacher_id: int) -> None:
    page_header("05 / RECORDS", "Records", "Attendance history and CSV export.")
    st.divider()
    rows = list_subject_records(teacher_id)
    if not rows:
        st.caption("No attendance taken yet.")
        return

    table = [
        {
            "Date": row["attendance_date"],
            "Subject": row["subject_name"],
            "Present / Total": f"{row['present']} / {row['total']}",
        }
        for row in rows
    ]
    st.dataframe(table, use_container_width=True, hide_index=True)

    st.divider()
    eyebrow("DATE DETAIL")
    subjects = list_teacher_subjects(teacher_id)
    subj_map = {f"{s['name']} ({s['subject_code']})": s for s in subjects}
    chosen_label = st.selectbox("Subject", options=list(subj_map.keys()), key="rec_subj_sel")
    chosen_subj = subj_map[chosen_label]
    dates = list_subject_dates(teacher_id, chosen_subj["subject_id"])
    if not dates:
        st.caption("No attendance recorded for this subject yet.")
        return

    chosen_date = st.selectbox(
        "Date", options=dates, format_func=lambda d: d.isoformat(), key="rec_date_sel"
    )
    detail = date_detail(teacher_id, chosen_subj["subject_id"], chosen_date)
    st.download_button(
        "Download CSV",
        data=to_csv(detail),
        file_name=f"{chosen_subj['subject_code']}_{chosen_date.isoformat()}.csv",
        mime="text/csv",
        key="rec_csv_btn",
    )

    for entry in detail:
        label_text, tone = _STATUS_TONE.get(entry["status"], ("Absent", "danger"))
        conf = f"{entry['confidence']:.2f}" if entry["confidence"] is not None else "--"
        with st.container(border=True, key=f"rec_row_{entry['roll_no']}"):
            c1, c2, c3 = st.columns([3, 2, 2], vertical_alignment="center")
            with c1:
                st.markdown(
                    '<div style="font-size: 1.04rem; font-weight: 500;">'
                    f'{html.escape(entry["name"])}</div>'
                    '<div style="font-family: \'JetBrains Mono\', monospace; '
                    f'font-size: 0.88rem; color: {get_tokens()["muted"]};">'
                    f'{html.escape(entry["roll_no"])}</div>',
                    unsafe_allow_html=True,
                )
            with c2:
                st.markdown(chip(label_text, tone=tone), unsafe_allow_html=True)
            with c3:
                st.markdown(
                    '<div style="font-family: \'JetBrains Mono\', monospace; '
                    f'font-size: 0.88rem; color: {get_tokens()["muted"]};">'
                    f'{html.escape(entry["method"].upper())} · {conf}</div>',
                    unsafe_allow_html=True,
                )


def _analytics_page(teacher_id: int) -> None:
    page_header("06 / ANALYTICS", "Analytics", "Attendance trends, bands, and match confidence.")
    subjects = list_teacher_subjects(teacher_id)
    if not subjects:
        st.caption("Create a subject first to see analytics.")
        return

    options = {f"{s['name']} ({s['subject_code']})": s["subject_id"] for s in subjects}
    label = st.selectbox("Subject", options=list(options.keys()), key="ana_subj_sel")
    subject_id = options[label]

    trend = attendance_trend(teacher_id, subject_id)
    bands = student_bands(teacher_id, subject_id)
    methods = method_split(teacher_id, subject_id)
    conf = confidence_summary(teacher_id, subject_id)
    low = low_attendance(teacher_id, subject_id)

    avg_pct = (
        f"{round(sum(t['percent'] for t in trend) / len(trend), 1):.1f}%"
        if trend
        else "0%"
    )
    avg_conf = f"{conf['mean']:.2f}" if conf["mean"] is not None else "--"
    stat_strip(
        [
            ("Classes held", len(trend)),
            ("Avg attendance", avg_pct),
            ("Below 75%", len(low)),
            ("Avg confidence", avg_conf),
        ]
    )
    st.divider()

    if not trend:
        st.caption("No attendance recorded for this subject yet.")
        return

    eyebrow("ATTENDANCE TREND")
    trend_df = pd.DataFrame(trend)
    st.line_chart(trend_df.set_index("date")["percent"], use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        eyebrow("STUDENT BANDS")
        band_df = pd.DataFrame(
            {
                "Band": ["Below 60", "60 to 75", "75 to 90", "90 and up"],
                "Students": [
                    bands["below_60"],
                    bands["60_to_75"],
                    bands["75_to_90"],
                    bands["90_and_up"],
                ],
            }
        )
        st.bar_chart(band_df.set_index("Band")["Students"], use_container_width=True)
    with c2:
        eyebrow("MARKING METHODS")
        method_rows = [{"Method": k, "Rows": v} for k, v in methods.items()]
        st.dataframe(method_rows, use_container_width=True, hide_index=True)


def _shortage_page(teacher_id: int) -> None:
    page_header("07 / SHORTAGE", "Shortage alerts", "Track students against the 75% requirement.")
    subjects = list_teacher_subjects(teacher_id)
    if not subjects:
        st.caption("Create a subject first to check shortage alerts.")
        return

    options = {f"{s['name']} ({s['subject_code']})": s for s in subjects}
    label = st.selectbox("Subject", options=list(options.keys()), key="short_subj_sel")
    subj = options[label]
    rows = subject_shortage(teacher_id, subj["subject_id"])

    in_shortage = sum(1 for r in rows if r["status"] == "Shortage")
    on_watch = sum(1 for r in rows if r["status"] == "Watch")
    stat_strip([("Students", len(rows)), ("In shortage", in_shortage), ("On watch", on_watch)])
    st.divider()

    if not rows:
        st.caption("No students enrolled in this subject yet.")
        return

    st.download_button(
        "Download CSV",
        data=shortage_to_csv(rows),
        file_name=f"{subj['subject_code']}_shortage.csv",
        mime="text/csv",
        key="short_csv_btn",
    )

    tone_map = {"OK": "success", "Watch": "neutral", "Shortage": "danger"}
    for r in rows:
        sid = r["student_id"]
        with st.container(border=True, key=f"short_row_{sid}"):
            c1, c2, c3 = st.columns([3, 3, 2], vertical_alignment="center")
            with c1:
                st.markdown(
                    '<div style="font-size: 1.04rem; font-weight: 500;">'
                    f'{html.escape(r["name"])}</div>'
                    '<div style="font-family: \'JetBrains Mono\', monospace; '
                    f'font-size: 0.88rem; color: {get_tokens()["muted"]};">'
                    f'{html.escape(r["roll_no"])}</div>',
                    unsafe_allow_html=True,
                )
            with c2:
                st.caption(f"{r['attended']} / {r['total']} ({r['percent']:.1f}%)")
                st.progress(max(0.0, min(1.0, r["percent"] / 100.0)))
            with c3:
                badge = chip(r["status"], tone=tone_map[r["status"]])
                extra = (
                    '<div style="font-family: \'JetBrains Mono\', monospace; '
                    f'font-size: 0.86rem; color: {get_tokens()["muted"]}; margin-top: 0.35rem;">'
                    f'Needs {r["needed"]} more</div>'
                    if r["needed"] > 0
                    else ""
                )
                st.markdown(badge + extra, unsafe_allow_html=True)


def _evaluation_page() -> None:
    page_header(
        "08 / EVALUATION",
        "Evaluation",
        "Measure FAR, FRR, and threshold tradeoffs on a labeled photo folder.",
    )
    st.caption(
        "FAR (false accept rate) is how often another person is wrongly matched. "
        "FRR (false reject rate) is how often the right person is wrongly rejected. "
        "EER is where both rates match."
    )

    datasets = list_datasets()
    encoders = available_encoders()
    if not datasets:
        st.info("Put a labeled photo folder in data/eval/ to start.")
        return
    if not encoders:
        st.error("No face encoder backends are installed.")
        return

    c1, c2, c3 = st.columns([3, 2, 2], vertical_alignment="bottom")
    with c1:
        ds_name = st.selectbox("Dataset", options=datasets, key="eval_ds_sel")
    with c2:
        enc_name = st.selectbox("Encoder", options=encoders, key="eval_enc_sel")
    with c3:
        if st.button(
            "Run evaluation", type="primary", use_container_width=True, key="eval_run_btn"
        ):
            try:
                with st.spinner("Running evaluation..."):
                    st.session_state["eval_result"] = run_evaluation(ds_name, enc_name)
                st.toast("Evaluation complete")
                st.rerun()
            except ServiceError as exc:
                st.error(str(exc))

    result = st.session_state.get("eval_result")
    if not result:
        return

    st.divider()
    default_id = result["identification_default"]
    stat_strip(
        [
            ("People", result["people_count"]),
            ("Images used", result["stats"]["images_used"]),
            ("EER", f"{result['eer']:.2%}"),
            ("ID accuracy", f"{default_id['accuracy']:.2%}"),
        ]
    )

    threshold = st.slider(
        "Similarity threshold",
        min_value=0.20,
        max_value=0.80,
        value=float(config.HIGH_THRESHOLD),
        step=0.01,
        key="eval_thresh_slider",
    )
    curve = result["curve"]
    thresholds = curve["thresholds"]
    idx = min(range(len(thresholds)), key=lambda i: abs(thresholds[i] - threshold))
    t_key = f"{thresholds[idx]:.2f}"
    id_at_t = result["identification_by_threshold"].get(t_key, default_id)

    stat_strip(
        [
            ("FAR", f"{curve['far'][idx]:.2%}"),
            ("FRR", f"{curve['frr'][idx]:.2%}"),
            ("Accuracy", f"{id_at_t['accuracy']:.2%}"),
            ("Unknown rate", f"{id_at_t['unknown_rate']:.2%}"),
        ]
    )

    curve_df = pd.DataFrame(
        {
            "Threshold": thresholds + thresholds,
            "Rate": curve["far"] + curve["frr"],
            "Metric": ["FAR"] * len(thresholds) + ["FRR"] * len(thresholds),
        }
    )
    line = (
        alt.Chart(curve_df)
        .mark_line()
        .encode(
            x="Threshold:Q",
            y=alt.Y("Rate:Q", title="Rate"),
            color=alt.Color(
                "Metric:N",
                scale=alt.Scale(
                    domain=["FAR", "FRR"],
                    range=[get_tokens()["danger"], get_tokens()["success"]],
                ),
            ),
        )
    )
    rule = alt.Chart(pd.DataFrame({"Threshold": [thresholds[idx]]})).mark_rule(
        color=get_tokens()["accent"], strokeDash=[4, 4]
    ).encode(x="Threshold:Q")
    st.altair_chart((line + rule).properties(height=280), use_container_width=True)

    labels = id_at_t.get("labels") or []
    matrix = id_at_t.get("matrix") or []
    if labels and matrix:
        eyebrow("CONFUSION MATRIX")
        if len(labels) > 30:
            st.caption("Showing the first 30 people in the heatmap.")
            labels_show = labels[:30]
            col_names = labels_show + ["unknown"]
            mat_rows = [row[:30] + [row[-1]] for row in matrix[:30]]
        else:
            labels_show = labels
            col_names = labels_show + ["unknown"]
            mat_rows = matrix

        heat_rows = []
        for r_idx, true_lbl in enumerate(labels_show):
            for c_idx, pred_lbl in enumerate(col_names):
                heat_rows.append(
                    {"Actual": true_lbl, "Predicted": pred_lbl, "Count": mat_rows[r_idx][c_idx]}
                )
        heat_df = pd.DataFrame(heat_rows)
        heatmap = (
            alt.Chart(heat_df)
            .mark_rect()
            .encode(
                x=alt.X("Predicted:N", sort=col_names),
                y=alt.Y("Actual:N", sort=labels_show),
                color=alt.Color("Count:Q", scale=alt.Scale(scheme="blues")),
                tooltip=["Actual", "Predicted", "Count"],
            )
            .properties(height=min(420, max(180, len(labels_show) * 24)))
        )
        st.altair_chart(heatmap, use_container_width=True)

    recs = result.get("recommendations") or {}
    if recs:
        high = recs.get("high", {})
        low = recs.get("low", {})
        with st.container(border=True):
            eyebrow("RECOMMENDED THRESHOLDS")
            st.write(
                f"High (`FAR <= 0.1%`): **{high.get('threshold', 0):.2f}** "
                f"(FRR {high.get('frr', 0):.2%}) · "
                f"Low (`FAR <= 1.0%`): **{low.get('threshold', 0):.2f}** "
                f"(FRR {low.get('frr', 0):.2%})"
            )
            st.caption("Copy chosen values into HIGH_THRESHOLD and LOW_THRESHOLD in .env.")

    st.caption(
        "Note: numbers reflect this dataset only. Small or well-lit datasets look stronger "
        "than busy classroom photos."
    )
    st.download_button(
        "Download results (JSON)",
        data=json.dumps(result, indent=2),
        file_name=f"eval_{result['dataset']}_{result['encoder']}.json",
        mime="application/json",
        key="eval_json_btn",
    )


def teacher_screen() -> None:
    """Render teacher auth when logged out, or the teacher dashboard when signed in."""
    user = st.session_state.get("user")
    if not user:
        _render_auth()
        return

    tid = user["teacher_id"]
    pending = pending_count(tid)
    page = sidebar_nav(
        [
            "Subjects",
            "Take attendance",
            "Live session",
            "Review",
            "Records",
            "Analytics",
            "Shortage",
            "Evaluation",
        ],
        "teacher_page",
        user["name"],
        badge_counts={"Review": pending},
    )
    if page == "Subjects":
        _subjects_page(tid)
    elif page == "Take attendance":
        _take_attendance_page(tid)
    elif page == "Live session":
        _live_session_page(tid)
    elif page == "Review":
        _review_page(tid)
    elif page == "Records":
        _records_page(tid)
    elif page == "Analytics":
        _analytics_page(tid)
    elif page == "Shortage":
        _shortage_page(tid)
    else:
        _evaluation_page()
