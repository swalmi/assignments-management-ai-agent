-- ============================================================
-- DEMO DATA — lets you play with the system right away!
-- ============================================================

-- --- Students (8 students, 2 sections) ---
INSERT INTO students (student_id, name, telegram_id, section) VALUES
('S1001', 'Alice Wonderland',   '101', 'A'),
('S1002', 'Bob TheBuilder',     '102', 'A'),
('S1003', 'Charlie Chocolate',  '103', 'A'),
('S1004', 'Diana Dragon',       '104', 'A'),
('S1005', 'Eve Explorer',       '105', 'B'),
('S1006', 'Frank Future',       '106', 'B'),
('S1007', 'Grace Hopper',       '107', 'B'),
('S1008', 'Hank Pym',           '108', 'B');

-- --- Assignments (3 assignments with realistic deadlines) ---
INSERT INTO assignments (title, drive_folder_id, deadline) VALUES
('Assignment 1 - Python Basics',      'folder_demo_01', NOW() + INTERVAL '1 day'),
('Assignment 2 - Data Structures',    'folder_demo_02', NOW() + INTERVAL '3 days'),
('Assignment 3 - Algorithms',         'folder_demo_03', NOW() + INTERVAL '7 days');

-- --- Submissions (some students have submitted, some haven't) ---
-- Assignment 1: 5 out of 8 submitted (3 missing)
INSERT INTO submissions (assignment_id, student_id, submitted_at) VALUES
(1, 1, NOW() - INTERVAL '2 hours'),
(1, 2, NOW() - INTERVAL '5 hours'),
(1, 4, NOW() - INTERVAL '1 hour'),
(1, 5, NOW() - INTERVAL '3 hours'),
(1, 7, NOW() - INTERVAL '4 hours');

-- Assignment 2: 3 out of 8 submitted (5 missing)
INSERT INTO submissions (assignment_id, student_id, submitted_at) VALUES
(2, 1, NOW() - INTERVAL '1 day'),
(2, 3, NOW() - INTERVAL '12 hours'),
(2, 6, NOW() - INTERVAL '2 hours');

-- Assignment 3: no one has submitted yet (all 8 missing)
-- (no rows inserted = all students missing)