-- Presently database schema.
-- Run this script once in the Supabase SQL Editor for a fresh project.

create extension if not exists vector;

create table teachers (
    teacher_id bigint generated always as identity primary key,
    username text unique not null,
    password_hash text not null,
    name text not null
);

create table students (
    student_id bigint generated always as identity primary key,
    roll_no text unique not null,
    name text not null,
    password_hash text not null,
    face_embedding vector(512) null,
    consent_at timestamptz null
);

create table subjects (
    subject_id bigint generated always as identity primary key,
    subject_code text not null,
    name text not null,
    join_code text unique not null,
    teacher_id bigint not null references teachers(teacher_id) on delete cascade
);

create table enrollments (
    subject_id bigint not null references subjects(subject_id) on delete cascade,
    student_id bigint not null references students(student_id) on delete cascade,
    primary key (subject_id, student_id)
);

create table attendance_logs (
    id bigint generated always as identity primary key,
    subject_id bigint not null references subjects(subject_id) on delete cascade,
    student_id bigint not null references students(student_id) on delete cascade,
    attendance_date date not null,
    status text not null check (status in ('present', 'absent', 'pending_review')),
    confidence real null,
    method text not null default 'face' check (method in ('face', 'manual', 'self')),
    liveness_passed boolean null,
    marked_at timestamptz not null default now(),
    unique (subject_id, student_id, attendance_date)
);

create table class_sessions (
    session_id bigint generated always as identity primary key,
    subject_id bigint not null references subjects(subject_id) on delete cascade,
    attendance_date date not null,
    opens_at timestamptz not null default now(),
    closes_at timestamptz not null,
    closed_early boolean not null default false,
    qr_secret text not null
);

alter table teachers enable row level security;
alter table students enable row level security;
alter table subjects enable row level security;
alter table enrollments enable row level security;
alter table attendance_logs enable row level security;
alter table class_sessions enable row level security;

grant usage on schema public to service_role;
grant select, insert, update, delete on table
    teachers,
    students,
    subjects,
    enrollments,
    attendance_logs,
    class_sessions
to service_role;
grant usage, select on all sequences in schema public to service_role;
