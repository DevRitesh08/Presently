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

## Live sessions and liveness check

1. Teachers open a timed window (`1` to `60` minutes) from `Live session`. Checked-in students appear automatically every 5 seconds.
2. Students open `Check in`, take a neutral front-facing photo, then take a second photo turning their head left or right within 60 seconds.
3. Liveness scope: the head-turn challenge stops holding up a static photo to the camera, because a flat print cannot turn on cue. It does not defend against video replay or 3D masks.
4. To calibrate left/right yaw sign for your webcam, run:
   ```bash
   python scripts/check_yaw.py neutral.jpg turned.jpg
   ```
   and adjust `YAW_SIGN` in `src/services/liveness_service.py` if needed.
5. Both check-in photos stay in memory only and are discarded immediately after verification.
6. If upgrading an existing Supabase database, run `sql/migrations/004_sessions_and_liveness.sql` in the SQL Editor.

## Evaluation

- FAR (false accept rate) measures how often another person is wrongly matched as a student.
- FRR (false reject rate) measures how often the right student is wrongly rejected.
- EER (equal error rate) is the threshold where FAR and FRR meet. Raising the threshold lowers FAR and raises FRR.

To evaluate on your own labeled images:

1. Place folders under `data/eval/<dataset>/<person_id>/<image>.jpg` (at least 2 images per person; `data/eval/` is gitignored).
2. Open the `Evaluation` page in the teacher dashboard to compare encoders (`insightface` 512-d and optional `dlib` 128-d) with a live threshold slider, or run:
   ```bash
   python scripts/eval_report.py --dataset <name> --encoder insightface
   ```
3. Copy the suggested `HIGH_THRESHOLD` and `LOW_THRESHOLD` values into `.env`.

Note: metrics depend heavily on the dataset. Small, clean datasets give optimistic numbers compared to crowded classroom lighting.

| Encoder | Dim | EER | ID accuracy (0.50) | Notes |
|---|---|---|---|---|
| `insightface` | 512 | placeholder | placeholder | Run `scripts/eval_report.py` on your dataset |
| `dlib` | 128 | placeholder | placeholder | Optional comparison via `requirements-extra.txt` |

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
