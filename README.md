# Presently

A face-recognition attendance app built with Streamlit and Supabase.

## Problem

Taking manual roll-call in class eats up lecture time, and paper sheets make proxy attendance easy to get away with. Presently replaces roll-call with face checks so teachers and students can keep accurate attendance logs.

## Setup

Create a virtual environment, install dependencies, and set up `.env`:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

1. Open the Supabase SQL Editor and run `sql/schema.sql`.
2. Add your `SUPABASE_URL` and `SUPABASE_KEY` (`service_role` key) to `.env`.
3. Never commit `.env` or expose the `service_role` key in client code.

## Run locally

```bash
streamlit run app.py
```

Set `ENCODER_BACKEND=insightface` in `.env` (default). On the first face enrollment, InsightFace downloads the `buffalo_l` model weights (about 300 MB) to your local user cache outside this repo. Note that InsightFace pretrained models are for non-commercial research use only.

## Face enrollment and privacy

- Before a student can open the camera, they must give explicit consent (`consent_at` timestamp).
- Enrollment takes 3 to 5 camera photos, checks detection confidence, face size, sharpness, and cross-photo consistency, then averages them into one 512-d unit vector stored in `students.face_embedding`.
- Raw camera photos are never written to disk or saved in the database.
- Students can re-enroll or delete their face template and consent record at any time from `Face profile`.

## Taking attendance

1. Open `Take attendance`, choose a subject and date (defaults to today in IST), and add 1 to 6 photos via upload or camera.
2. Presently detects faces at 1280x1280 and compares each face to enrolled students using cosine similarity (`src/services/face_match.py`):
   - `0.50` or above with a `0.05` gap over the next best student marks `present`.
   - `0.35` to `0.50` (or closer than `0.05`) marks `pending_review` for the Review queue.
   - Below `0.35` is treated as unmatched.
3. For group photos, shoot in even lighting so faces are at least about 40 px wide; two shots from the left and right sides of the room help cover wide classrooms.
4. Classroom photos stay in memory during analysis and are discarded on save, discard, or logout.
5. If upgrading an existing Supabase database, run `sql/migrations/003_attendance_method.sql` in the SQL Editor.

## Folder structure

```text
Presently/
├── app.py                  # Streamlit entry point and role router
├── sql/                    # PostgreSQL + pgvector schema and migrations
├── src/
│   ├── database/           # Supabase client config and plain DB helpers
│   ├── screens/            # Thin Streamlit UI screens
│   ├── components/         # Shared UI components
│   ├── services/           # Business logic layer
│   └── utils/              # Config, IST dates, join codes, session, theme
└── .streamlit/config.toml  # Dark theme config
```
