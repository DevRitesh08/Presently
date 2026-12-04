-- Migration 003: add method column to attendance_logs ('face' or 'manual').
-- Run this once in the Supabase SQL Editor on an existing project.

alter table attendance_logs
    add column if not exists method text not null default 'face'
    check (method in ('face', 'manual'));
