import io
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest
from PIL import Image

from src.components import sidebar_nav, subject_row, visuals
from src.components.chip import chip
from src.database.db import parse_pgvector
from src.utils import config, session, styles
from src.utils.annotate import draw_boxes
from src.utils.codes import generate_join_code
from src.utils.images import make_thumbnail_bytes, to_rgb_array
from src.utils.timeutil import now_ist, today_ist


def test_session_helpers(monkeypatch):
    fake_st = SimpleNamespace(session_state={})
    monkeypatch.setattr(session, "st", fake_st)

    session.init_session()
    assert fake_st.session_state["role"] is None
    assert session.get_theme() == "dark"
    session.toggle_theme()
    assert session.get_theme() == "light"
    assert styles.get_tokens()["bg"] != styles.DARK_TOKENS["bg"]
    assert fake_st.session_state["pending_join_code"] is None
    assert fake_st.session_state["pending_checkin"] is None

    fake_st.session_state["pending_join_code"] = "JOIN99"
    session.login("student", {"student_id": 1, "name": "Asha"})
    assert fake_st.session_state["role"] == "student"

    session.logout()
    assert fake_st.session_state["role"] is None
    assert fake_st.session_state["user"] is None
    assert fake_st.session_state["pending_join_code"] == "JOIN99"


def test_ist_date_differs_from_utc_after_midnight_ist():
    utc_dt = datetime(2026, 6, 15, 19, 30, tzinfo=timezone.utc)
    assert utc_dt.date() == date(2026, 6, 15)
    assert now_ist(utc_dt).hour == 1
    assert today_ist(utc_dt) == date(2026, 6, 16)


def test_generate_join_code_rules():
    for _ in range(40):
        code = generate_join_code()
        assert len(code) == 6
        assert code == code.upper()
        assert not (set(code) & set("0O1IL"))
    with pytest.raises(ValueError):
        generate_join_code(0)


def test_images_and_annotate_helpers():
    buf = io.BytesIO()
    Image.new("RGB", (3000, 1500), color=(40, 80, 120)).save(buf, format="PNG")
    buf.seek(0)

    arr_1280 = to_rgb_array(buf)
    assert arr_1280.shape == (640, 1280, 3)

    buf.seek(0)
    arr_2560 = to_rgb_array(buf, max_side=2560)
    assert arr_2560.shape == (1280, 2560, 3)

    thumb = make_thumbnail_bytes(arr_1280)
    assert max(Image.open(io.BytesIO(thumb)).size) <= 96

    png = draw_boxes(arr_2560, [{"box": (10, 10, 200, 200), "label": "CS01", "status": "present"}])
    out_img = Image.open(io.BytesIO(png))
    assert out_img.format == "PNG"
    assert max(out_img.size) <= 1024


def test_parse_pgvector():
    assert parse_pgvector(None) is None
    assert parse_pgvector("[0.1,-0.2,0.3]") == [0.1, -0.2, 0.3]
    assert parse_pgvector([1, 2]) == [1.0, 2.0]


def test_html_escaping_and_sidebar_default(monkeypatch):
    bad = "<script>alert(1)</script>"
    assert "<script>" not in chip(bad)
    assert "&lt;script&gt;" in chip(bad)

    captured = []

    class _Col:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    fake_st = SimpleNamespace(
        container=lambda **kw: _Col(),
        columns=lambda spec, **kw: [_Col() for _ in spec],
        markdown=lambda body, **kw: captured.append(body),
        progress=lambda v: None,
    )
    monkeypatch.setattr(subject_row, "st", fake_st)
    subject_row.subject_row(bad, bad, stats=[bad])
    joined = "\n".join(captured)
    assert "<script>" not in joined
    assert "&lt;script&gt;" in joined

    nav_state = {}
    nav_st = SimpleNamespace(
        session_state=nav_state,
        sidebar=_Col(),
        markdown=lambda *a, **kw: None,
        radio=lambda label, options, index=0, **kw: options[index],
        divider=lambda: None,
        button=lambda *a, **kw: False,
    )
    monkeypatch.setattr(sidebar_nav, "st", nav_st)
    monkeypatch.setattr(styles, "st", nav_st)
    monkeypatch.setattr(session, "st", nav_st)
    active = sidebar_nav.sidebar_nav(["Subjects", "Records"], "tp", "Dr. Rao")
    assert active == "Subjects"


def test_visuals_fallback_and_asset_lookup(tmp_path, monkeypatch):
    img_path = tmp_path / "teacher.png"
    Image.new("RGB", (64, 64), color=(20, 20, 24)).save(img_path)
    assert visuals.find_asset("teacher", asset_dir=tmp_path) == img_path
    assert visuals.find_asset("missing", asset_dir=tmp_path) is None

    rendered = []
    fake_st = SimpleNamespace(
        session_state={"theme": "dark"},
        markdown=lambda body, **kw: rendered.append(body),
    )
    monkeypatch.setattr(visuals, "st", fake_st)
    monkeypatch.setattr(session, "st", fake_st)
    monkeypatch.setattr(visuals, "_ASSET_DIRS", (tmp_path,))
    visuals.render_visual("teacher")
    visuals.render_visual("student")
    assert "data:image/webp;base64," in rendered[0]
    assert "<svg" in rendered[1]


def test_config_reads_st_secrets_fallback(monkeypatch):
    import streamlit as st

    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.setattr(st, "secrets", {"SUPABASE_URL": "https://demo.supabase.co"})
    assert config.get_setting("SUPABASE_URL") == "https://demo.supabase.co"
    monkeypatch.setenv("SUPABASE_URL", "https://env.supabase.co")
    assert config.get_setting("SUPABASE_URL") == "https://env.supabase.co"
