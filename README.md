# Presently

A face-recognition attendance app built with Streamlit and Supabase.

## Problem

Taking manual roll-call in class eats up lecture time, and paper sign-in sheets make proxy attendance easy to fake. Presently replaces paper roll-call with classroom photo matching and live QR self check-ins backed by Postgres and pgvector.

## Screenshots

### Landing & Portal Selection
![Presently landing portals](docs/screenshots/landing.png)

### Teacher Dashboard & Subjects
![Teacher subjects dashboard](docs/screenshots/teacher_dashboard.png)

### Take Attendance (Classroom Group Photos)
![Classroom group photo attendance](docs/screenshots/take_attendance.png)

### Live Session (Rotating 30s QR Check-In)
![Live rotating QR session](docs/screenshots/live_checkin.png)

### Student Classes & Shortage Notices
![Student dashboard and shortage notice](docs/screenshots/student_dashboard.png)

## Features

**For teachers**
- Create subjects with auto-generated 6-character join codes and shareable QR links (`?join-code=`).
- Take attendance from 1 to 6 classroom photos with annotated bounding boxes and instant status overrides.
- Open timed live self check-in sessions (1 to 60 minutes) with 30-second rotating QR codes and auto-refreshing check-in lists.
- Resolve uncertain matches in the `Review` queue (`pending_review` -> `present` or `absent`).
- View `Records`, download per-date CSV sheets, inspect `Analytics` charts, check the `Shortage` list (below 75%), and run threshold experiments in `Evaluation`.

**For students**
- Join and leave subjects by code or QR link and track per-subject attendance percentages.
- See shortage warnings and exact classes-needed counts when below the 75% cutoff.
- Complete explicit biometric consent and 3-to-5 photo camera face enrollment (kept as one 512-d unit vector; re-enroll or delete anytime).
- Check in live during class via QR link plus a 60-second left/right head-turn liveness challenge.
- Download all personal account, enrollment, and attendance records as JSON, or permanently delete the account from `Privacy`.

## How Face Matching and Evaluation Work

Presently uses `InsightFace` (`buffalo_l`) to detect faces at `1280x1280` and encode each aligned face into a unit-length 512-number vector (`src/services/face_encoder/insightface_encoder.py`). During enrollment, 3 to 5 camera frames are checked for single-face framing, detection confidence, minimum width, Laplacian sharpness, and cross-photo similarity before averaging them into one normalized template in `students.face_embedding`. Raw photos stay in memory and are never written to disk or the database.

During attendance (`src/services/face_match.py`), each detected face larger than `MIN_FACE_WIDTH` (`40` px) is compared against enrolled class members by cosine similarity:
- `>= HIGH_THRESHOLD` (`0.50`) and at least `MARGIN` (`0.05`) above the runner-up marks `present`.
- Between `LOW_THRESHOLD` (`0.35`) and `0.50`, or closer than `0.05` to the runner-up, routes the student to `pending_review`.
- Below `0.35` stays unmatched.

The `Evaluation` page and `scripts/eval_report.py` measure FAR (false accept rate), FRR (false reject rate), EER (equal error rate), and rank-1 identification accuracy on labeled folders (`data/eval/<dataset>/<person_id>/*.jpg`) so teachers can tune `.env` thresholds on their own lighting conditions. Metrics depend on the evaluation dataset: clean mugshots score higher than wide-angle classroom photos.

| Encoder | Vector Dim | EER | ID Accuracy (0.50) | Notes |
|---|---|---|---|---|
| `insightface` | 512 | Run locally to measure | Run locally to measure | Default app encoder (`buffalo_l` on CPU) |
| `dlib` | 128 | Run locally to measure | Run locally to measure | Optional offline comparison via `requirements-extra.txt` |

## Setup

Create a virtual environment, install dependencies, and prepare `.env`:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

On macOS or Linux, activate with `source .venv/bin/activate` and use `cp .env.example .env`.

### Supabase database setup

**Fresh database:** open the Supabase SQL Editor and run [sql/schema.sql](sql/schema.sql).

**Existing database upgrade:** run the migrations you have not applied yet, in order:
1. [sql/migrations/002_student_password.sql](sql/migrations/002_student_password.sql)
2. [sql/migrations/003_attendance_method.sql](sql/migrations/003_attendance_method.sql)
3. [sql/migrations/004_sessions_and_liveness.sql](sql/migrations/004_sessions_and_liveness.sql)
4. [sql/migrations/005_student_cascade.sql](sql/migrations/005_student_cascade.sql)

Put your `SUPABASE_URL` and `SUPABASE_KEY` (`service_role` key) into `.env`. Never commit `.env` or `.streamlit/secrets.toml`.

## Run Locally

```bash
streamlit run app.py
```

By default, `ENCODER_BACKEND=insightface` downloads the `buffalo_l` model weights (around 300 MB) to your user cache outside the repository on first use. InsightFace pretrained weights are licensed for non-commercial research use only.

To calibrate left/right webcam yaw direction for self check-in liveness:

```bash
python scripts/check_yaw.py neutral.jpg turned.jpg
```

To generate an evaluation Markdown report on a local dataset under `data/eval/`:

```bash
python scripts/eval_report.py --dataset <name> --encoder insightface
```

## Tests and CI

Tests run completely offline against an in-memory `FakeDB` (`tests/conftest.py`) and `FakeEncoder`:

```bash
pip install -r requirements-dev.txt
ruff check .
python -m pytest -q
```

GitHub Actions (`.github/workflows/ci.yml`) runs `ruff`, `pytest`, a headless Streamlit `AppTest` smoke check with `ENCODER_BACKEND=fake`, and a tracked-file hygiene check on every push and pull request to `main`.

## Docker

Create a configured `.env` first, then start the container with Docker Compose:

```bash
docker compose up --build
```

The container serves the app on `http://localhost:8501`, exposes a Streamlit healthcheck at `/_stcore/health`, and mounts a persistent `insightface_cache` volume for downloaded model weights.

## Folder Structure

```text
Presently/
├── app.py                     # Entry point, deep-link handler, role router
├── scripts/                   # Yaw sign calibration and evaluation report CLIs
├── sql/                       # PostgreSQL + pgvector schema and migrations 002-005
├── src/
│   ├── components/            # Shared UI chips, rows, navigation, and modal dialogs
│   ├── database/              # Supabase client config and DB query helpers
│   ├── eval/                  # Dataset loader, embedding cache, FAR/FRR/EER metrics
│   ├── screens/               # Thin Streamlit screens (home, teacher, student)
│   ├── services/              # Auth, subjects, face matching, sessions, analytics, privacy
│   └── utils/                 # Config, IST dates, codes, image helpers, theme CSS
└── tests/                     # Offline pytest unit, service, and AppTest suites
```

Further documentation:
- Architecture and flow diagrams: [docs/architecture.md](docs/architecture.md)
- Complete tracked file index: [docs/file-guide.md](docs/file-guide.md)
- Privacy policy and data controls: [PRIVACY.md](PRIVACY.md)

## Limitations

- **Liveness scope:** The head-turn challenge detects static photo spoofing because a printed photo cannot turn left or right on demand. It does not guard against video replay attacks or 3D masks.
- **Dataset-dependent thresholds:** The default cosine cutoffs (`0.50` present, `0.35` review, `0.05` margin) work as starting points and should be tuned via the `Evaluation` page for your classroom cameras and lighting.
- **Model licensing:** Default `InsightFace` `buffalo_l` pretrained weights carry a non-commercial research license.
- **In-memory security state:** Login throttling (`src/services/throttle.py`) and anti-replay nonces (`src/services/self_checkin_service.py`) live in process memory per server instance rather than a shared Redis store.
- **UI constraints:** Built on Streamlit for rapid full-stack delivery rather than a separate API/frontend stack.

## Roadmap

- Extract `src/services/` into a dedicated FastAPI service exposing REST endpoints under `/api/`.
- Replace the Streamlit screens with a React client backed by `/api/` while preserving `Supabase`, `FaceEncoder`, and service contracts.
