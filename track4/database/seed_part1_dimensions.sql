-- SEED PART 1: DIMENSIONS — 3 Faculties under UCAR (Université de Carthage)
-- Run FIRST

INSERT INTO dim_faculty (faculty_id, faculty_name, dean_name, established_year, city) VALUES
('a0000000-0000-0000-0000-000000000001'::uuid, 'ENSTAB - École Nationale des Sciences et Technologies Avancées de Borj Cédria', 'Dr. Ahmed Ben Salah', 2012, 'Borj Cédria'),
('a0000000-0000-0000-0000-000000000002'::uuid, 'FSB - Faculté des Sciences de Bizerte', 'Dr. Fatma Gharbi', 1990, 'Bizerte'),
('a0000000-0000-0000-0000-000000000003'::uuid, 'EPT - École Polytechnique de Tunisie', 'Dr. Karim Mejri', 1991, 'La Marsa');

INSERT INTO dim_academic_year (year_id, label, start_date, end_date, is_current) VALUES
('b0000000-0000-0000-0000-000000000001'::uuid, '2022-2023', '2022-09-15', '2023-06-30', FALSE),
('b0000000-0000-0000-0000-000000000002'::uuid, '2023-2024', '2023-09-15', '2024-06-30', FALSE),
('b0000000-0000-0000-0000-000000000003'::uuid, '2024-2025', '2024-09-15', '2025-06-30', TRUE);

INSERT INTO dim_department (department_id, faculty_id, dept_name) VALUES
('c0000000-0000-0000-0000-000000000001'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'Département SIC - Systèmes Industriels et Compétitivité'),
('c0000000-0000-0000-0000-000000000002'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'Département SETP - Système Énergétique et Technologies Propres'),
('c0000000-0000-0000-0000-000000000003'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, 'Département Mathématiques'),
('c0000000-0000-0000-0000-000000000004'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, 'Département Physique'),
('c0000000-0000-0000-0000-000000000005'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'Département Mathématiques Appliquées'),
('c0000000-0000-0000-0000-000000000006'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'Département Électronique et Mécanique');

INSERT INTO dim_program (program_id, faculty_id, program_name, degree_level, duration_years) VALUES
('d0000000-0000-0000-0000-000000000001'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'Ingénieur SIC - Systèmes Industriels et Compétitivité', 'Ingénieur', 3),
('d0000000-0000-0000-0000-000000000002'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'Ingénieur SETP - Système Énergétique et Technologies Propres', 'Ingénieur', 3),
('d0000000-0000-0000-0000-000000000003'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, 'Licence Mathématiques', 'Licence', 3),
('d0000000-0000-0000-0000-000000000004'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, 'Master Physique Fondamentale', 'Master', 2),
('d0000000-0000-0000-0000-000000000005'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'Ingénieur Polytechnicien', 'Ingénieur', 4),
('d0000000-0000-0000-0000-000000000006'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'Ingénieur Polytechnicien - Spécialité Électronique', 'Ingénieur', 4);

INSERT INTO dim_course (course_id, program_id, course_code, course_name, credits, semester) VALUES
('e0000000-0000-0000-0000-000000000001'::uuid, 'd0000000-0000-0000-0000-000000000001'::uuid, 'INF301', 'Algorithmique Avancée', 4, 1),
('e0000000-0000-0000-0000-000000000002'::uuid, 'd0000000-0000-0000-0000-000000000001'::uuid, 'INF302', 'Bases de Données', 3, 1),
('e0000000-0000-0000-0000-000000000003'::uuid, 'd0000000-0000-0000-0000-000000000001'::uuid, 'INF401', 'Intelligence Artificielle', 4, 2),
('e0000000-0000-0000-0000-000000000004'::uuid, 'd0000000-0000-0000-0000-000000000002'::uuid, 'BIO201', 'Biologie Moléculaire', 3, 1),
('e0000000-0000-0000-0000-000000000005'::uuid, 'd0000000-0000-0000-0000-000000000002'::uuid, 'BIO202', 'Génie Génétique', 4, 2),
('e0000000-0000-0000-0000-000000000006'::uuid, 'd0000000-0000-0000-0000-000000000003'::uuid, 'MAT101', 'Analyse Réelle', 4, 1),
('e0000000-0000-0000-0000-000000000007'::uuid, 'd0000000-0000-0000-0000-000000000003'::uuid, 'MAT102', 'Algèbre Linéaire', 3, 2),
('e0000000-0000-0000-0000-000000000008'::uuid, 'd0000000-0000-0000-0000-000000000004'::uuid, 'PHY501', 'Mécanique Quantique', 4, 1),
('e0000000-0000-0000-0000-000000000009'::uuid, 'd0000000-0000-0000-0000-000000000005'::uuid, 'GC301', 'Résistance des Matériaux', 4, 1),
('e0000000-0000-0000-0000-000000000010'::uuid, 'd0000000-0000-0000-0000-000000000005'::uuid, 'GC302', 'Béton Armé', 3, 2),
('e0000000-0000-0000-0000-000000000011'::uuid, 'd0000000-0000-0000-0000-000000000006'::uuid, 'EL301', 'Électronique de Puissance', 4, 1),
('e0000000-0000-0000-0000-000000000012'::uuid, 'd0000000-0000-0000-0000-000000000006'::uuid, 'EL302', 'Automatique', 3, 2);

INSERT INTO dim_student (student_id, faculty_id, program_id, student_code, full_name, date_of_birth, gender, cohort_year, nationality, enrollment_status) VALUES
('f0000000-0000-0000-0000-000000000001'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'd0000000-0000-0000-0000-000000000001'::uuid, 'STU-001', 'Yassine Ben Ali', '2001-03-15', 'Male', 2022, 'Tunisian', 'active'),
('f0000000-0000-0000-0000-000000000002'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'd0000000-0000-0000-0000-000000000001'::uuid, 'STU-002', 'Amira Bouazizi', '2001-07-22', 'Female', 2022, 'Tunisian', 'active'),
('f0000000-0000-0000-0000-000000000003'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'd0000000-0000-0000-0000-000000000001'::uuid, 'STU-003', 'Khalil Trabelsi', '2000-11-08', 'Male', 2022, 'Tunisian', 'graduated'),
('f0000000-0000-0000-0000-000000000004'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'd0000000-0000-0000-0000-000000000002'::uuid, 'STU-004', 'Nour Hammami', '2002-01-30', 'Female', 2023, 'Tunisian', 'active'),
('f0000000-0000-0000-0000-000000000005'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'd0000000-0000-0000-0000-000000000002'::uuid, 'STU-005', 'Omar Jebali', '2001-05-14', 'Male', 2023, 'Tunisian', 'dropped_out'),
('f0000000-0000-0000-0000-000000000006'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, 'd0000000-0000-0000-0000-000000000003'::uuid, 'STU-006', 'Salma Khelifi', '2001-09-03', 'Female', 2022, 'Tunisian', 'active'),
('f0000000-0000-0000-0000-000000000007'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, 'd0000000-0000-0000-0000-000000000003'::uuid, 'STU-007', 'Amine Mansouri', '2002-04-18', 'Male', 2023, 'Tunisian', 'active'),
('f0000000-0000-0000-0000-000000000008'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, 'd0000000-0000-0000-0000-000000000004'::uuid, 'STU-008', 'Rania Cherif', '2000-12-25', 'Female', 2022, 'Tunisian', 'graduated'),
('f0000000-0000-0000-0000-000000000009'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'd0000000-0000-0000-0000-000000000005'::uuid, 'STU-009', 'Mehdi Saidi', '2002-08-07', 'Male', 2023, 'Tunisian', 'active'),
('f0000000-0000-0000-0000-000000000010'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'd0000000-0000-0000-0000-000000000005'::uuid, 'STU-010', 'Ines Bouzid', '2003-02-14', 'Female', 2024, 'Tunisian', 'active'),
('f0000000-0000-0000-0000-000000000011'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'd0000000-0000-0000-0000-000000000006'::uuid, 'STU-011', 'Bilel Gharbi', '2001-11-20', 'Male', 2022, 'Tunisian', 'graduated'),
('f0000000-0000-0000-0000-000000000012'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'd0000000-0000-0000-0000-000000000006'::uuid, 'STU-012', 'Hana Mrad', '2002-06-11', 'Female', 2023, 'Tunisian', 'active');

INSERT INTO dim_staff (staff_id, faculty_id, department_id, staff_code, full_name, role_type, contract_type, hire_date, grade, is_active) VALUES
('10000000-0000-0000-0000-000000000001'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'c0000000-0000-0000-0000-000000000001'::uuid, 'STF-001', 'Prof. Mohamed Dridi', 'teaching', 'permanent', '2010-09-01', 'Professeur', TRUE),
('10000000-0000-0000-0000-000000000002'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'c0000000-0000-0000-0000-000000000002'::uuid, 'STF-002', 'Dr. Sana Meddeb', 'teaching', 'permanent', '2015-09-01', 'Maître Assistant', TRUE),
('10000000-0000-0000-0000-000000000003'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, NULL, 'STF-003', 'Mariem Sfar', 'administrative', 'permanent', '2012-01-15', 'Attaché', TRUE),
('10000000-0000-0000-0000-000000000004'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, 'c0000000-0000-0000-0000-000000000003'::uuid, 'STF-004', 'Prof. Lotfi Bouzaiane', 'teaching', 'permanent', '2005-09-01', 'Professeur', TRUE),
('10000000-0000-0000-0000-000000000005'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, 'c0000000-0000-0000-0000-000000000004'::uuid, 'STF-005', 'Dr. Amel Nouri', 'teaching', 'fixed_term', '2019-09-01', 'Maître Assistant', TRUE),
('10000000-0000-0000-0000-000000000006'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, NULL, 'STF-006', 'Karim Riahi', 'administrative', 'permanent', '2016-01-01', 'Secrétaire', TRUE),
('10000000-0000-0000-0000-000000000007'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'c0000000-0000-0000-0000-000000000005'::uuid, 'STF-007', 'Prof. Raouf Belhaj', 'teaching', 'permanent', '2008-09-01', 'Professeur', TRUE),
('10000000-0000-0000-0000-000000000008'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'c0000000-0000-0000-0000-000000000006'::uuid, 'STF-008', 'Dr. Leila Hamdi', 'teaching', 'permanent', '2014-09-01', 'Maître de Conférences', TRUE),
('10000000-0000-0000-0000-000000000009'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, NULL, 'STF-009', 'Wafa Slouma', 'administrative', 'permanent', '2017-03-01', 'Attaché', TRUE);

UPDATE dim_department SET head_staff_id = '10000000-0000-0000-0000-000000000001'::uuid WHERE department_id = 'c0000000-0000-0000-0000-000000000001'::uuid;
UPDATE dim_department SET head_staff_id = '10000000-0000-0000-0000-000000000002'::uuid WHERE department_id = 'c0000000-0000-0000-0000-000000000002'::uuid;
UPDATE dim_department SET head_staff_id = '10000000-0000-0000-0000-000000000004'::uuid WHERE department_id = 'c0000000-0000-0000-0000-000000000003'::uuid;
UPDATE dim_department SET head_staff_id = '10000000-0000-0000-0000-000000000005'::uuid WHERE department_id = 'c0000000-0000-0000-0000-000000000004'::uuid;
UPDATE dim_department SET head_staff_id = '10000000-0000-0000-0000-000000000007'::uuid WHERE department_id = 'c0000000-0000-0000-0000-000000000005'::uuid;
UPDATE dim_department SET head_staff_id = '10000000-0000-0000-0000-000000000008'::uuid WHERE department_id = 'c0000000-0000-0000-0000-000000000006'::uuid;

INSERT INTO dim_researcher (researcher_id, staff_id, h_index, research_domain, research_lab, is_phd_supervisor) VALUES
('20000000-0000-0000-0000-000000000001'::uuid, '10000000-0000-0000-0000-000000000001'::uuid, 12, 'Machine Learning', 'LISI Lab', TRUE),
('20000000-0000-0000-0000-000000000002'::uuid, '10000000-0000-0000-0000-000000000002'::uuid, 18, 'Biotechnologie Végétale', 'CBBC Lab', TRUE),
('20000000-0000-0000-0000-000000000003'::uuid, '10000000-0000-0000-0000-000000000004'::uuid, 15, 'Analyse Numérique', 'LAMSIN Lab', TRUE),
('20000000-0000-0000-0000-000000000004'::uuid, '10000000-0000-0000-0000-000000000007'::uuid, 10, 'Structures Parasismiques', 'LGCE Lab', TRUE),
('20000000-0000-0000-0000-000000000005'::uuid, '10000000-0000-0000-0000-000000000008'::uuid, 8, 'Systèmes Embarqués', 'LSET Lab', FALSE);

INSERT INTO dim_graduate (graduate_id, student_id, graduation_year, program_id, final_gpa, graduation_date) VALUES
('30000000-0000-0000-0000-000000000001'::uuid, 'f0000000-0000-0000-0000-000000000003'::uuid, 2024, 'd0000000-0000-0000-0000-000000000001'::uuid, 14.50, '2024-06-30'),
('30000000-0000-0000-0000-000000000002'::uuid, 'f0000000-0000-0000-0000-000000000008'::uuid, 2024, 'd0000000-0000-0000-0000-000000000004'::uuid, 15.20, '2024-06-30'),
('30000000-0000-0000-0000-000000000003'::uuid, 'f0000000-0000-0000-0000-000000000011'::uuid, 2024, 'd0000000-0000-0000-0000-000000000006'::uuid, 13.80, '2024-06-30');

INSERT INTO dim_employer_partner (partner_id, faculty_id, partner_name, country, is_international, sector, agreement_start, agreement_end, agreement_type, is_active) VALUES
('40000000-0000-0000-0000-000000000001'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'Telnet Holding', 'Tunisia', FALSE, 'IT Services', '2022-01-01', '2025-12-31', 'Internship', TRUE),
('40000000-0000-0000-0000-000000000002'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'Airbus Defence', 'France', TRUE, 'Aerospace', '2021-06-01', '2025-06-01', 'R&D', TRUE),
('40000000-0000-0000-0000-000000000003'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, 'Institut Pasteur', 'Tunisia', FALSE, 'Research', '2020-01-01', '2026-01-01', 'Research', TRUE),
('40000000-0000-0000-0000-000000000004'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'STEG', 'Tunisia', FALSE, 'Energy', '2019-01-01', '2025-12-31', 'Employment', TRUE),
('40000000-0000-0000-0000-000000000005'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'Bouygues Construction', 'France', TRUE, 'Construction', '2023-01-01', '2027-01-01', 'Internship', TRUE);

INSERT INTO dim_budget_category (category_id, category_name, parent_category_id, type) VALUES
('50000000-0000-0000-0000-000000000001'::uuid, 'Personnel', NULL, 'personnel'),
('50000000-0000-0000-0000-000000000002'::uuid, 'Infrastructure', NULL, 'infrastructure'),
('50000000-0000-0000-0000-000000000003'::uuid, 'Recherche', NULL, 'research'),
('50000000-0000-0000-0000-000000000004'::uuid, 'Fonctionnement', NULL, 'operational'),
('50000000-0000-0000-0000-000000000005'::uuid, 'Salaires Enseignants', '50000000-0000-0000-0000-000000000001'::uuid, 'personnel'),
('50000000-0000-0000-0000-000000000006'::uuid, 'Équipements Labo', '50000000-0000-0000-0000-000000000002'::uuid, 'capital');

INSERT INTO dim_facility (facility_id, faculty_id, name, type, area_sqm, construction_year, accessibility_score, has_elevator, wheelchair_access, parking_spaces) VALUES
('60000000-0000-0000-0000-000000000001'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'Bâtiment Principal ENSTAB', 'building', 5000, 2003, 7.5, TRUE, TRUE, 50),
('60000000-0000-0000-0000-000000000002'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'Laboratoire Informatique', 'lab', 800, 2010, 8.0, TRUE, TRUE, 0),
('60000000-0000-0000-0000-000000000003'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, 'Bloc A - FSB', 'building', 8000, 1975, 5.5, FALSE, FALSE, 100),
('60000000-0000-0000-0000-000000000004'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, 'Labo Physique FSB', 'lab', 1200, 1980, 6.0, FALSE, TRUE, 0),
('60000000-0000-0000-0000-000000000005'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'Bâtiment Central EPT', 'building', 10000, 1995, 8.5, TRUE, TRUE, 120),
('60000000-0000-0000-0000-000000000006'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'Labo Génie Civil EPT', 'lab', 1500, 2005, 9.0, TRUE, TRUE, 0);

INSERT INTO dim_room (room_id, facility_id, room_code, room_type, capacity, floor, has_projector, has_smartboard, has_ac, is_accessible) VALUES
('70000000-0000-0000-0000-000000000001'::uuid, '60000000-0000-0000-0000-000000000001'::uuid, 'ENSTAB-A101', 'amphitheater', 200, 1, TRUE, TRUE, TRUE, TRUE),
('70000000-0000-0000-0000-000000000002'::uuid, '60000000-0000-0000-0000-000000000001'::uuid, 'ENSTAB-S201', 'classroom', 40, 2, TRUE, FALSE, TRUE, TRUE),
('70000000-0000-0000-0000-000000000003'::uuid, '60000000-0000-0000-0000-000000000002'::uuid, 'ENSTAB-LAB1', 'lab', 30, 0, TRUE, TRUE, TRUE, TRUE),
('70000000-0000-0000-0000-000000000004'::uuid, '60000000-0000-0000-0000-000000000003'::uuid, 'FSB-AMPH1', 'amphitheater', 300, 0, TRUE, FALSE, FALSE, FALSE),
('70000000-0000-0000-0000-000000000005'::uuid, '60000000-0000-0000-0000-000000000003'::uuid, 'FSB-C102', 'classroom', 50, 1, TRUE, FALSE, TRUE, FALSE),
('70000000-0000-0000-0000-000000000006'::uuid, '60000000-0000-0000-0000-000000000005'::uuid, 'EPT-AMPH1', 'amphitheater', 250, 0, TRUE, TRUE, TRUE, TRUE),
('70000000-0000-0000-0000-000000000007'::uuid, '60000000-0000-0000-0000-000000000005'::uuid, 'EPT-S301', 'classroom', 45, 3, TRUE, TRUE, TRUE, TRUE),
('70000000-0000-0000-0000-000000000008'::uuid, '60000000-0000-0000-0000-000000000006'::uuid, 'EPT-GC-LAB', 'lab', 35, 0, FALSE, FALSE, TRUE, TRUE);

INSERT INTO dim_partner_institution (partner_id, institution_name, country, city, institution_type, world_ranking, is_active, website) VALUES
('80000000-0000-0000-0000-000000000001'::uuid, 'Université Paris-Saclay', 'France', 'Paris', 'university', 15, TRUE, 'https://www.universite-paris-saclay.fr'),
('80000000-0000-0000-0000-000000000002'::uuid, 'Politecnico di Torino', 'Italy', 'Turin', 'university', 50, TRUE, 'https://www.polito.it'),
('80000000-0000-0000-0000-000000000003'::uuid, 'INRIA', 'France', 'Paris', 'research_center', NULL, TRUE, 'https://www.inria.fr'),
('80000000-0000-0000-0000-000000000004'::uuid, 'Université de Sfax', 'Tunisia', 'Sfax', 'university', NULL, TRUE, 'https://www.uss.rnu.tn');

SELECT 'Part 1 seeded OK — 3 UCAR Faculties' AS status;
