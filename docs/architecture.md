# Architecture

Presently separates Streamlit presentation code, business rules, face encoding, and Supabase persistence into distinct layers so core logic can be tested offline without a database or ML runtime.

## Layer Overview

```mermaid
flowchart TD
    APP["app.py (Router and Deep Links)"] --> SCR["src/screens/ (home, teacher, student)"]
    SCR --> CMP["src/components/ (chips, rows, nav, dialogs)"]
    SCR --> SRV["src/services/ (auth, subjects, consent, enrollment, attendance, sessions, analytics, privacy)"]
    CMP --> SRV
    SRV --> ENC["src/services/face_encoder/ (InsightFace, Dlib, Fake)"]
    SRV --> DB["src/database/db.py and config.py (Supabase client)"]
    DB --> PG["Supabase PostgreSQL + pgvector"]
    EVAL["src/eval/ and scripts/ (offline evaluation and calibration)"] --> ENC
```

## Key Flows

### Classroom Group Photo Attendance

```mermaid
sequenceDiagram
    actor Teacher
    participant UI as "teacher.py"
    participant Att as "attendance_service.py"
    participant Enc as "FaceEncoder"
    participant Match as "face_match.py"
    participant DB as "db.py / Supabase"

    Teacher->>UI: Upload 1-6 classroom photos + date
    UI->>Att: analyze_photos(teacher_id, subject_id, images)
    Att->>DB: Load roster and enrolled face vectors
    Att->>Enc: Detect faces (1280x1280) and extract 512-d vectors
    Att->>Match: Score cosine similarity (HIGH=0.50, LOW=0.35, MARGIN=0.05)
    Match-->>UI: Annotated images + draft roster statuses
    Teacher->>UI: Review or override statuses, then click Save
    UI->>Att: save_attendance(teacher_id, subject_id, date, rows)
    Att->>DB: Preserve earlier self check-ins unless edited, upsert attendance_logs
```

### Live Self Check-In with QR and Liveness

```mermaid
sequenceDiagram
    actor Teacher
    actor Student
    participant TUI as "teacher.py Live panel"
    participant SUI as "student.py Check in"
    participant Srv as "session + self_checkin services"
    participant Live as "liveness_service + FaceEncoder"
    participant DB as "db.py / Supabase"

    Teacher->>Srv: open_session(subject_id, minutes)
    Srv->>DB: Insert class_sessions row with per-session qr_secret
    loop Every 5 seconds
        TUI->>TUI: Compute 30s HMAC token and render QR link
    end
    Student->>SUI: Scan QR (?checkin=session_id.token)
    SUI->>Srv: begin(student_id, session_id, token)
    Srv->>Srv: Verify HMAC window, consent, and face enrollment
    Srv-->>SUI: Signed challenge nonce (turn_left or turn_right, 60s TTL)
    Student->>SUI: Capture neutral photo + head-turn photo
    SUI->>Srv: submit(student_id, session_id, challenge, neutral, action)
    Srv->>Live: Check pose yaw delta, single face, and identity cosine match
    Srv->>DB: Upsert attendance_logs (present, method=self, liveness_ok=true)
```

## Why It Is Built This Way

- **Thin UI boundary:** Modules in `src/screens/` and `src/components/` handle Streamlit widgets and state only. They never import Supabase, bcrypt, OpenCV, InsightFace, or ONNX Runtime directly, and never read `password_hash` or raw embedding columns.
- **Swappable encoder backend:** Every face path talks to the `FaceEncoder` interface in `src/services/face_encoder/base.py`. Running with `ENCODER_BACKEND=insightface` uses 512-d vectors for production matching, `dlib` supports 128-d comparison in offline evaluation, and `fake` runs deterministic tests in CI without downloading model weights.
- **Plain database module with in-test fake:** `src/database/db.py` holds the Supabase queries and pgvector formatting in one place using the `service_role` key on the server. During tests, `tests/conftest.py` replaces every function on `src.database.db` with an in-memory `FakeDB` via `monkeypatch`, keeping the production data layer simple while allowing offline end-to-end runs.
- **Single attendance table (`attendance_logs`):** Teacher group scans, manual overrides, review approvals, and student self check-ins all write to `attendance_logs` keyed by `(subject_id, student_id, attendance_date)`. Saving group attendance preserves an existing `present` row with `method='self'` unless the teacher explicitly overrides that student.
- **Privacy by design:** Camera images and group photos stay in memory for the duration of a request and are never written to disk or Supabase Storage. Only one averaged 512-d unit vector per student is stored after explicit consent (`consent_at`).
