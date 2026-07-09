-- ============================================================
-- DATABASE SCHEMA
-- ============================================================
-- This file runs automatically when Postgres starts up.
-- It creates the tables we need to track students,
-- assignments, and who has submitted what.

-- --- Students ---
-- Each row = one student in the class.
CREATE TABLE students (
    id SERIAL PRIMARY KEY,
    student_id VARCHAR(50) UNIQUE NOT NULL,   -- e.g. "S12345"
    name VARCHAR(255) NOT NULL,               -- student's full name
    telegram_id VARCHAR(100),                 -- their Telegram chat ID (for sending reminders)
    section VARCHAR(50)                       -- which section they belong to (e.g. "A" or "B")
);

-- --- Assignments ---
-- Each row = one homework assignment given by the professor.
CREATE TABLE assignments (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,               -- assignment name, e.g. "Assignment 1"
    drive_folder_id VARCHAR(255),             -- Google Drive folder where submissions go
    deadline TIMESTAMP NOT NULL,              -- when it's due
    reminder_sent BOOLEAN DEFAULT FALSE       -- have we already sent a reminder? (so we don't spam)
);

-- --- Submissions ---
-- Each row = one student submitting one assignment.
-- The UNIQUE constraint means a student can only submit once per assignment.
CREATE TABLE submissions (
    id SERIAL PRIMARY KEY,
    assignment_id INT REFERENCES assignments(id),
    student_id INT REFERENCES students(id),
    submitted_at TIMESTAMP NOT NULL,
    UNIQUE(assignment_id, student_id)
);