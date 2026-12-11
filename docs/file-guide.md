# File Guide

Inventory of every tracked file in Presently, grouped by directory.

## Root

- `.dockerignore`: Excludes `.venv`, `.env`, local caches, tests, and model weights from Docker build contexts.
- `.env.example`: Template listing required Supabase credentials, timezone, domain, encoder backend, and threshold variables.
- `.gitignore`: Excludes secrets, `.venv`, local `data/` datasets/caches, model binaries, and bytecode files.
- `.python-version`: Pins the project Python version (`3.13`).
- `Dockerfile`: Container image definition based on `python:3.13-slim` with OpenCV system libraries and Streamlit entrypoint.
- `LICENSE`: MIT license for the repository.
- `PRIVACY.md`: Plain-language summary of stored fields, in-memory image handling, and student export/deletion controls.
- `README.md`: Project overview, setup instructions, migration steps, evaluation workflow, and limitations.
- `app.py`: Streamlit entry point that configures the page, applies CSS tokens, handles `?join-code=` and `?checkin=` links, and routes by role.
- `compose.yml`: Docker Compose service definition exposing port `8501`, loading `.env`, persisting the InsightFace cache volume, and defining a healthcheck.
- `packages.txt`: Debian system libraries (`libgl1`, `libglib2.0-0`, `libgomp1`) required by OpenCV and InsightFace on Streamlit Community Cloud.
- `requirements-base.txt`: Shared core runtime dependencies excluding InsightFace and ONNX Runtime.
- `requirements-dev.txt`: Development and CI dependencies (`requirements-base.txt` plus `pytest`, `ruff`, and `matplotlib`).
- `requirements-extra.txt`: Optional `dlib` (`face-recognition` and `dlib-bin`) dependencies for offline encoder evaluation comparisons.
- `requirements.txt`: Full application dependencies (`requirements-base.txt` plus `insightface` and `onnxruntime`).
- `ruff.toml`: Linter configuration (`line-length = 100`, rules `E`, `F`, `I`).

## `.devcontainer/`

- `.devcontainer/devcontainer.json`: GitHub Codespaces and VS Code devcontainer configuration added on origin.

## `.github/workflows/`

- `.github/workflows/ci.yml`: GitHub Actions workflow running `ruff check .`, `pytest -q`, `AppTest` smoke check, and tracked-file hygiene validation.

## `.streamlit/`

- `.streamlit/config.toml`: Dark editorial Streamlit theme palette and font configuration.

## `docs/`

- `docs/architecture.md`: Layer diagram, attendance/check-in sequence diagrams, and design rationale.
- `docs/face_enroll.png`: Minimalist biometric face-contour illustration rendered on the consent onboarding card.
- `docs/file-guide.md`: Tracked repository file index (this document).
- `docs/screenshots/landing.png`: Screenshot of the dark editorial Teacher and Student portal cards.
- `docs/screenshots/live_checkin.png`: Screenshot of the rotating 30s QR live check-in session view.
- `docs/screenshots/student_dashboard.png`: Screenshot of the student classes overview with shortage notices.
- `docs/screenshots/take_attendance.png`: Screenshot of the classroom group photo attendance capture view.
- `docs/screenshots/teacher_dashboard.png`: Screenshot of the teacher subjects overview and stat cards.
- `docs/student.png`: Dark-editorial Student portal illustration rendered on the landing and login views.
- `docs/teacher.png`: Dark-editorial Teacher portal illustration rendered on the landing and login views.

## `scripts/`

- `scripts/check_yaw.py`: CLI helper comparing neutral vs head-turned photos to verify `YAW_SIGN` calibration for your webcam.
- `scripts/eval_report.py`: CLI tool running FAR/FRR/EER and identification evaluation on a labeled folder under `data/eval/`.

## `sql/`

- `sql/schema.sql`: Full Postgres and pgvector schema with RLS policies, indexes, and `service_role` grants for all six tables.
- `sql/migrations/002_student_password.sql`: Adds `password_hash` column to `students`.
- `sql/migrations/003_attendance_method.sql`: Adds `method` (`face`, `manual`, `self`) and `marked_at` columns to `attendance_logs`.
- `sql/migrations/004_sessions_and_liveness.sql`: Creates `class_sessions` table and adds `liveness_ok` column to `attendance_logs`.
- `sql/migrations/005_student_cascade.sql`: Replaces foreign keys referencing `students(student_id)` with `ON DELETE CASCADE` for clean account deletion.

## `src/components/`

- `src/components/chip.py`: Renders HTML-escaped monospace pill badges (`neutral`, `success`, `danger`).
- `src/components/dialog_auto_enroll.py`: Modal confirming class join when a student lands via `?join-code=`.
- `src/components/dialog_create_subject.py`: Teacher modal form for creating a new subject with a generated join code.
- `src/components/dialog_delete_account.py`: Student modal requiring password confirmation before deleting their account.
- `src/components/dialog_delete_face.py`: Student modal confirming deletion of their stored face template and consent record.
- `src/components/dialog_enroll.py`: Student modal for joining a class using a 6-character join code.
- `src/components/dialog_share_subject.py`: Teacher modal displaying a subject's join URL, join code, and QR code.
- `src/components/sidebar_nav.py`: Sidebar navigation component rendering role pages, signed-in user name, pending review count badge, and logout button.
- `src/components/stat_strip.py`: Renders a row of top-level metric tiles.
- `src/components/subject_row.py`: Renders a bordered subject summary card with badge chips, mono stats, optional progress bar, and action slot.
- `src/components/visuals.py`: Loads framed custom illustrations from `docs/` or `docs/assets/` with minimalist SVG fallbacks.

## `src/database/`

- `src/database/config.py`: Builds and caches the Supabase client from `SUPABASE_URL` and `SUPABASE_KEY`.
- `src/database/db.py`: Plain data-access functions for teachers, students, face templates, subjects, enrollments, attendance logs, sessions, and cascades.

## `src/eval/`

- `src/eval/dataset.py`: Lists and loads labeled identity image folders under `data/eval/` with path-traversal checks.
- `src/eval/embed.py`: Extracts and caches per-image normalized embeddings under `data/eval_cache/`.
- `src/eval/metrics.py`: Computes genuine/impostor similarity pairs, FAR/FRR curves, EER, confusion stats, threshold recommendations, and gallery identification accuracy.

## `src/screens/`

- `src/screens/home.py`: Logged-out landing screen where users pick Teacher or Student.
- `src/screens/student.py`: Student auth screens plus My classes (with shortage notices), Self check-in, Face profile, and Privacy pages.
- `src/screens/teacher.py`: Teacher auth screens plus Subjects, Take attendance, Live session, Review queue, Records + CSV, Analytics, Shortage, and Evaluation pages.

## `src/services/`

- `src/services/analytics_service.py`: Computes per-date attendance trend, status distribution, method breakdown, and confidence histogram.
- `src/services/attendance_service.py`: Runs classroom photo detection/matching and saves attendance while preserving earlier self check-ins.
- `src/services/auth_service.py`: Validates registration/login input, hashes passwords with bcrypt, applies login throttling, and strips sensitive fields.
- `src/services/consent_service.py`: Records explicit biometric consent timestamps and clears face templates plus consent on withdrawal.
- `src/services/enrollment_service.py`: Validates 3 to 5 quality-checked photos, checks cross-photo consistency, and stores the averaged unit face vector.
- `src/services/errors.py`: Shared `ServiceError` domain exception raised by service modules and displayed cleanly in UI screens.
- `src/services/evaluation_service.py`: Orchestrates dataset loading, cached embedding extraction, and evaluation metrics for the teacher UI and CLI.
- `src/services/face_match.py`: Matches detected faces against enrolled class vectors using `HIGH_THRESHOLD`, `LOW_THRESHOLD`, `MARGIN`, and `MIN_FACE_WIDTH`.
- `src/services/face_quality.py`: Checks photo face count, detection confidence, bounding-box size, Laplacian blur sharpness, and multi-photo embedding consistency.
- `src/services/liveness_service.py`: Creates signed short-lived head-turn challenges and validates yaw movement between neutral and turned frames.
- `src/services/privacy_service.py`: Builds sanitized student JSON data exports and verifies passwords before deleting student accounts.
- `src/services/qr_service.py`: Generates and verifies 30-second rotating HMAC-SHA256 tokens and builds/parses `?checkin=` links.
- `src/services/records_service.py`: Aggregates attendance summaries, date breakdowns, CSV exports, and student enrollment deletion rules.
- `src/services/review_service.py`: Lists `pending_review` attendance logs for a teacher and resolves them to `present` or `absent`.
- `src/services/self_checkin_service.py`: Coordinates QR token check, liveness challenge issuance, anti-replay tracking, identity verification, and self-attendance logging.
- `src/services/session_service.py`: Opens, closes, and queries timed live check-in sessions and live checked-in rosters.
- `src/services/shortage_service.py`: Computes attendance percentages, shortage status (`OK`, `Watch`, `Shortage`), classes needed to reach `SHORTAGE_PERCENT`, and student notices.
- `src/services/subject_service.py`: Creates subjects with retry-safe join codes, previews join links, and handles student joins/leaves.
- `src/services/throttle.py`: In-memory per-account sliding-window login failure limiter (5 failures in 15 minutes).

## `src/services/face_encoder/`

- `src/services/face_encoder/__init__.py`: Factory returning and caching `InsightFaceEncoder`, `DlibEncoder`, or `FakeEncoder`.
- `src/services/face_encoder/base.py`: `DetectedFace` dataclass, `FaceEncoder` protocol, and L2 normalization helper.
- `src/services/face_encoder/dlib_encoder.py`: Optional 128-d `face_recognition` encoder used for evaluation comparisons.
- `src/services/face_encoder/fake_encoder.py`: Deterministic zero-dependency encoder stub used by offline tests and CI.
- `src/services/face_encoder/insightface_encoder.py`: Production 512-d InsightFace (`buffalo_l`) CPU encoder extracting embeddings and head-pose yaw.

## `src/utils/`

- `src/utils/annotate.py`: Draws numbered color-coded bounding boxes and status/confidence tags onto reviewed classroom images.
- `src/utils/codes.py`: Generates 6-character join codes excluding look-alike characters (`0`, `O`, `1`, `I`, `L`).
- `src/utils/config.py`: Loads `.env` values and validates bounds for matching thresholds, shortage cutoff, timezone, domain, and encoder backend.
- `src/utils/images.py`: Converts uploaded/camera images to RGB NumPy arrays and generates small PNG preview thumbnails.
- `src/utils/session.py`: Initializes, signs in, and clears Streamlit `session_state` keys while keeping deep-link state intact cleanly.
- `src/utils/styles.py`: Defines dark theme CSS tokens and renders page headers, eyebrows, and logged-out branding.
- `src/utils/timeutil.py`: Converts and reads current time and dates in `APP_TZ` (`Asia/Kolkata` by default).

## `tests/`

- `tests/conftest.py`: In-memory `FakeDB` fixture monkeypatching `src.database.db` and configuring `ENCODER_BACKEND=fake` offline.
- `tests/test_auth_and_subjects.py`: Tests teacher/student registration, login throttling, secret stripping, join-code collisions, and subject records.
- `tests/test_e2e_flows.py`: Streamlit `AppTest` flow covering teacher registration, logout, `?join-code=` redirect, student registration, face lifecycle, export, and account deletion.
- `tests/test_face_and_attendance.py`: Tests encoder wrappers, photo quality checks, consent/enrollment math, matching thresholds, review resolution, and CSV export.
- `tests/test_sessions_eval_and_e.py`: Tests rotating QR tokens, liveness yaw validation, self check-in preservation, dataset evaluation/markdown, shortage math, analytics, and privacy deletion.
- `tests/test_utils.py`: Tests session helpers, IST date helpers, join codes, image annotation, `parse_pgvector`, HTML escaping in UI components, and navigation defaults.
