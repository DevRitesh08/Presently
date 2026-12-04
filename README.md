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
