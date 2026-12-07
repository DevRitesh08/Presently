-- Migration 005: cascade-delete attendance_logs when a student is deleted.
-- Run this once in the Supabase SQL Editor on an existing project.
-- Note: if your foreign key constraint has a different name, check it in the table inspector first.

alter table attendance_logs drop constraint if exists attendance_logs_student_id_fkey;
alter table attendance_logs add constraint attendance_logs_student_id_fkey
    foreign key (student_id) references students(student_id) on delete cascade;
