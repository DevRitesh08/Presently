-- Migration 004: add class_sessions table, attendance_logs.liveness_passed, and 'self' method.
-- Run this once in the Supabase SQL Editor on an existing project.

create table if not exists class_sessions (
    session_id bigint generated always as identity primary key,
    subject_id bigint not null references subjects(subject_id) on delete cascade,
    attendance_date date not null,
    opens_at timestamptz not null default now(),
    closes_at timestamptz not null,
    closed_early boolean not null default false,
    qr_secret text not null
);

alter table class_sessions enable row level security;

grant select, insert, update, delete on table class_sessions to service_role;
grant usage, select on all sequences in schema public to service_role;

alter table attendance_logs add column if not exists liveness_passed boolean;
alter table attendance_logs drop constraint if exists attendance_logs_method_check;
alter table attendance_logs add constraint attendance_logs_method_check
    check (method in ('face', 'manual', 'self'));
