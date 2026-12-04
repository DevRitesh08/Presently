-- Migration 002: add password_hash column to students for roll-number login.
-- Run this once in the Supabase SQL Editor on an existing project.

alter table students add column password_hash text;
