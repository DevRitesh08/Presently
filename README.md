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
