-- SEED PART 3: RESEARCH, INFRA, PARTNERSHIPS & KPIs — 3 UCAR Faculties
-- Run THIRD

INSERT INTO fact_publication (researcher_id, faculty_id, title, pub_type, publication_year, journal_or_venue, indexed_in, is_international, citation_count) VALUES
('20000000-0000-0000-0000-000000000001'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'Deep Learning for Arabic NLP', 'journal_article', 2024, 'IEEE Access', 'Scopus', TRUE, 15),
('20000000-0000-0000-0000-000000000001'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'CNN-Based Olive Disease Detection', 'journal_article', 2023, 'Computers and Electronics in Agriculture', 'WoS', TRUE, 22),
('20000000-0000-0000-0000-000000000002'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'CRISPR Applications in Date Palm', 'journal_article', 2024, 'Plant Biotechnology Journal', 'Scopus', TRUE, 5),
('20000000-0000-0000-0000-000000000003'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, 'Numerical Methods for PDEs', 'journal_article', 2024, 'Journal of Computational Mathematics', 'WoS', TRUE, 3),
('20000000-0000-0000-0000-000000000003'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, 'Finite Element Fluid Dynamics', 'conference_paper', 2023, 'ECCOMAS 2023', 'Scopus', TRUE, 7),
('20000000-0000-0000-0000-000000000004'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'Seismic Resistance of RC Frames', 'journal_article', 2024, 'Engineering Structures', 'WoS', TRUE, 9),
('20000000-0000-0000-0000-000000000004'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'Soil-Structure Interaction Models', 'conference_paper', 2023, 'WCEE 2023', 'Scopus', TRUE, 4),
('20000000-0000-0000-0000-000000000005'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'FPGA-Based Smart Grid Controller', 'journal_article', 2024, 'IEEE Trans on Industrial Electronics', 'WoS', TRUE, 6);

INSERT INTO fact_research_project (project_id, faculty_id, title, status, start_date, end_date, funding_amount, funding_source, funding_type, is_international, lead_researcher_id) VALUES
('90000000-0000-0000-0000-000000000001'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'AI for Smart Agriculture in Tunisia', 'active', '2023-01-01', '2025-12-31', 250000.00, 'EU Horizon Europe', 'european', TRUE, '20000000-0000-0000-0000-000000000001'::uuid),
('90000000-0000-0000-0000-000000000002'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'Valorisation des Bioressources', 'active', '2024-01-01', '2026-06-30', 180000.00, 'Ministère ESRS', 'national', FALSE, '20000000-0000-0000-0000-000000000002'::uuid),
('90000000-0000-0000-0000-000000000003'::uuid, 'a0000000-0000-0000-0000-000000000002'::uuid, 'Modélisation Mathématique du Climat', 'active', '2023-06-01', '2026-05-31', 150000.00, 'CNRS France', 'bilateral', TRUE, '20000000-0000-0000-0000-000000000003'::uuid),
('90000000-0000-0000-0000-000000000004'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'Reinforcement Parasismique Bâtiments', 'active', '2024-01-01', '2026-12-31', 200000.00, 'ANR Tunisie', 'national', FALSE, '20000000-0000-0000-0000-000000000004'::uuid),
('90000000-0000-0000-0000-000000000005'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'Smart Grid Optimization', 'completed', '2021-01-01', '2023-12-31', 95000.00, 'STEG R&D', 'private', FALSE, '20000000-0000-0000-0000-000000000005'::uuid);

INSERT INTO fact_patent (researcher_id, faculty_id, title, filing_date, grant_date, status, patent_office, patent_number) VALUES
('20000000-0000-0000-0000-000000000001'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'Détection maladies oliviers par drone', '2024-03-01', NULL, 'pending', 'INNORPI', 'TN-2024-0451'),
('20000000-0000-0000-0000-000000000002'::uuid, 'a0000000-0000-0000-0000-000000000001'::uuid, 'Procédé bioremédiation sols pollués', '2023-06-15', '2024-08-20', 'granted', 'INNORPI', 'TN-2023-0312'),
('20000000-0000-0000-0000-000000000005'::uuid, 'a0000000-0000-0000-0000-000000000003'::uuid, 'Contrôleur intelligent réseau électrique', '2024-01-10', NULL, 'filed', 'INNORPI', 'TN-2024-0089');

INSERT INTO fact_academic_partnership_research (project_id, partner_name, partner_country, is_international, role) VALUES
('90000000-0000-0000-0000-000000000001'::uuid, 'INRIA Sophia Antipolis', 'France', TRUE, 'co-investigator'),
('90000000-0000-0000-0000-000000000001'::uuid, 'University of Wageningen', 'Netherlands', TRUE, 'funder'),
('90000000-0000-0000-0000-000000000003'::uuid, 'CNRS Paris', 'France', TRUE, 'lead'),
('90000000-0000-0000-0000-000000000004'::uuid, 'Université de Sfax', 'Tunisia', FALSE, 'co-investigator');

INSERT INTO fact_room_usage (room_id, usage_date, slot, is_occupied, actual_attendees, purpose, booked_by) VALUES
('70000000-0000-0000-0000-000000000001'::uuid, '2024-10-01', '08:00-10:00', TRUE, 150, 'course', '10000000-0000-0000-0000-000000000001'::uuid),
('70000000-0000-0000-0000-000000000001'::uuid, '2024-10-01', '14:00-16:00', FALSE, NULL, NULL, NULL),
('70000000-0000-0000-0000-000000000002'::uuid, '2024-10-01', '08:00-10:00', TRUE, 35, 'course', '10000000-0000-0000-0000-000000000002'::uuid),
('70000000-0000-0000-0000-000000000004'::uuid, '2024-10-01', '08:00-10:00', TRUE, 250, 'course', '10000000-0000-0000-0000-000000000004'::uuid),
('70000000-0000-0000-0000-000000000004'::uuid, '2024-10-01', '14:00-16:00', FALSE, NULL, NULL, NULL),
('70000000-0000-0000-0000-000000000006'::uuid, '2024-10-01', '08:00-10:00', TRUE, 200, 'course', '10000000-0000-0000-0000-000000000007'::uuid),
('70000000-0000-0000-0000-000000000006'::uuid, '2024-10-01', '10:00-12:00', TRUE, 180, 'exam', NULL),
('70000000-0000-0000-0000-000000000006'::uuid, '2024-10-01', '14:00-16:00', FALSE, NULL, NULL, NULL),
('70000000-0000-0000-0000-000000000008'::uuid, '2024-10-01', '08:00-10:00', TRUE, 30, 'course', '10000000-0000-0000-0000-000000000007'::uuid);

INSERT INTO fact_it_equipment (facility_id, equipment_type, brand, model, purchase_date, warranty_end, condition, is_available, last_maintenance) VALUES
('60000000-0000-0000-0000-000000000002'::uuid, 'computer', 'Dell', 'OptiPlex 7090', '2022-09-01', '2025-09-01', 'good', TRUE, '2024-06-15'),
('60000000-0000-0000-0000-000000000002'::uuid, 'server', 'Dell', 'PowerEdge R740', '2023-03-01', '2026-03-01', 'new', TRUE, NULL),
('60000000-0000-0000-0000-000000000001'::uuid, 'projector', 'Epson', 'EB-X51', '2021-06-01', '2024-06-01', 'needs_repair', FALSE, '2024-01-20'),
('60000000-0000-0000-0000-000000000003'::uuid, 'computer', 'Lenovo', 'ThinkCentre M90', '2019-09-01', '2022-09-01', 'fair', TRUE, '2023-11-01'),
('60000000-0000-0000-0000-000000000005'::uuid, 'computer', 'HP', 'ProDesk 400', '2022-01-15', '2025-01-15', 'good', TRUE, '2024-05-01'),
('60000000-0000-0000-0000-000000000005'::uuid, 'smartboard', 'Samsung', 'Flip Pro', '2023-09-01', '2026-09-01', 'good', TRUE, NULL),
('60000000-0000-0000-0000-000000000006'::uuid, 'lab_device', 'Instron', '5982', '2024-04-01', '2027-04-01', 'new', TRUE, NULL),
('60000000-0000-0000-0000-000000000004'::uuid, 'lab_device', 'Bruker', 'D8 Advance', '2020-06-01', '2025-06-01', 'good', TRUE, '2024-05-01');

INSERT INTO fact_maintenance_work (facility_id, description, work_type, start_date, expected_end_date, actual_end_date, status, budget_allocated, budget_spent, contractor) VALUES
('60000000-0000-0000-0000-000000000001'::uuid, 'Installation panneaux solaires', 'upgrade', '2024-11-01', '2025-03-31', NULL, 'in_progress', 120000.00, 45000.00, 'SolarTech Tunisia'),
('60000000-0000-0000-0000-000000000003'::uuid, 'Réparation climatisation Bloc A', 'repair', '2024-09-01', '2024-09-15', '2024-09-20', 'completed', 15000.00, 14200.00, 'Climatic SARL'),
('60000000-0000-0000-0000-000000000003'::uuid, 'Mise aux normes accessibilité', 'renovation', '2025-01-15', '2025-06-30', NULL, 'in_progress', 200000.00, 30000.00, 'AccessiBuild'),
('60000000-0000-0000-0000-000000000005'::uuid, 'Rénovation amphithéâtre EPT', 'renovation', '2024-07-01', '2024-09-30', '2024-10-05', 'completed', 95000.00, 91000.00, 'BATAM Construction');

INSERT INTO fact_agreement (faculty_id, partner_id, agreement_type, start_date, end_date, status, domains_covered, signed_by) VALUES
('a0000000-0000-0000-0000-000000000001'::uuid, '80000000-0000-0000-0000-000000000001'::uuid, 'erasmus', '2022-01-01', '2027-01-01', 'active', 'Computer Science, AI', 'Dr. Ahmed Ben Salah'),
('a0000000-0000-0000-0000-000000000001'::uuid, '80000000-0000-0000-0000-000000000003'::uuid, 'research', '2023-01-01', '2026-01-01', 'active', 'AI, ML', 'Dr. Ahmed Ben Salah'),
('a0000000-0000-0000-0000-000000000002'::uuid, '80000000-0000-0000-0000-000000000001'::uuid, 'cotutelle', '2021-01-01', '2026-01-01', 'active', 'Mathematics', 'Dr. Fatma Gharbi'),
('a0000000-0000-0000-0000-000000000002'::uuid, '80000000-0000-0000-0000-000000000004'::uuid, 'mou', '2020-01-01', '2025-01-01', 'expired', 'Sciences', 'Dr. Fatma Gharbi'),
('a0000000-0000-0000-0000-000000000003'::uuid, '80000000-0000-0000-0000-000000000002'::uuid, 'double_degree', '2023-06-01', '2028-06-01', 'active', 'Engineering', 'Dr. Karim Mejri');

INSERT INTO fact_student_mobility (student_id, partner_id, direction, program_name, academic_year, start_date, end_date, duration_weeks, funding_source, status) VALUES
('f0000000-0000-0000-0000-000000000001'::uuid, '80000000-0000-0000-0000-000000000001'::uuid, 'outgoing', 'Erasmus+ Semester', '2023-2024', '2024-01-15', '2024-06-30', 24, 'Erasmus+', 'completed'),
('f0000000-0000-0000-0000-000000000003'::uuid, '80000000-0000-0000-0000-000000000002'::uuid, 'outgoing', 'Double Degree', '2023-2024', '2023-09-01', '2024-06-30', 40, 'Politecnico', 'completed'),
('f0000000-0000-0000-0000-000000000006'::uuid, '80000000-0000-0000-0000-000000000001'::uuid, 'outgoing', 'Summer School', '2023-2024', '2024-07-01', '2024-07-28', 4, 'Self-funded', 'completed'),
('f0000000-0000-0000-0000-000000000009'::uuid, '80000000-0000-0000-0000-000000000004'::uuid, 'incoming', 'Exchange', '2024-2025', '2024-09-15', '2025-01-31', 20, 'Bilateral', 'ongoing');

INSERT INTO fact_intl_project (faculty_id, partner_id, title, project_type, funding_body, start_date, end_date, status, budget) VALUES
('a0000000-0000-0000-0000-000000000001'::uuid, '80000000-0000-0000-0000-000000000003'::uuid, 'ERASMUS+ CBHE: Digital Skills', 'erasmus_plus', 'European Commission', '2023-01-01', '2026-01-01', 'active', 450000.00),
('a0000000-0000-0000-0000-000000000002'::uuid, '80000000-0000-0000-0000-000000000001'::uuid, 'Horizon Europe: Climate Modeling', 'horizon', 'European Commission', '2023-06-01', '2027-06-01', 'active', 380000.00),
('a0000000-0000-0000-0000-000000000003'::uuid, '80000000-0000-0000-0000-000000000002'::uuid, 'Joint Civil Engineering Lab', 'bilateral', 'MAE France-Tunisie', '2024-06-01', '2027-06-01', 'active', 200000.00);

INSERT INTO fact_academic_network (faculty_id, network_name, network_type, membership_start, is_active) VALUES
('a0000000-0000-0000-0000-000000000001'::uuid, 'Agence Universitaire de la Francophonie', 'AUF', '2005-01-01', TRUE),
('a0000000-0000-0000-0000-000000000001'::uuid, 'IEEE Computer Society', 'international', '2015-06-01', TRUE),
('a0000000-0000-0000-0000-000000000002'::uuid, 'Agence Universitaire de la Francophonie', 'AUF', '1998-01-01', TRUE),
('a0000000-0000-0000-0000-000000000002'::uuid, 'European University Association', 'EUA', '2008-01-01', TRUE),
('a0000000-0000-0000-0000-000000000003'::uuid, 'Agence Universitaire de la Francophonie', 'AUF', '2000-01-01', TRUE),
('a0000000-0000-0000-0000-000000000003'::uuid, 'Réseau Méditerranéen Écoles Ingénieurs', 'RMEI', '2010-01-01', TRUE),
('a0000000-0000-0000-0000-000000000003'::uuid, 'IEEE Power and Energy Society', 'international', '2018-01-01', TRUE);

-- KPI SUMMARIES

INSERT INTO kpi_academic_summary (faculty_id, academic_year, semester, total_students, success_rate, attendance_rate, dropout_rate, repetition_rate, avg_grade, progression_rate) VALUES
('a0000000-0000-0000-0000-000000000001'::uuid, '2022-2023', 'S1', 180, 78.50, 88.20, 5.00, 8.30, 12.80, 85.00),
('a0000000-0000-0000-0000-000000000001'::uuid, '2023-2024', 'S1', 195, 82.10, 90.50, 3.80, 6.50, 13.20, 88.50),
('a0000000-0000-0000-0000-000000000001'::uuid, '2024-2025', 'S1', 210, NULL, 91.00, NULL, NULL, NULL, NULL),
('a0000000-0000-0000-0000-000000000002'::uuid, '2022-2023', 'S1', 320, 75.00, 85.00, 6.20, 10.10, 12.20, 80.00),
('a0000000-0000-0000-0000-000000000002'::uuid, '2023-2024', 'S1', 340, 79.30, 87.80, 4.50, 7.80, 12.80, 84.00),
('a0000000-0000-0000-0000-000000000002'::uuid, '2024-2025', 'S1', 355, NULL, 89.50, NULL, NULL, NULL, NULL),
('a0000000-0000-0000-0000-000000000003'::uuid, '2022-2023', 'S1', 280, 80.20, 90.00, 4.00, 7.00, 13.00, 87.00),
('a0000000-0000-0000-0000-000000000003'::uuid, '2023-2024', 'S1', 300, 84.50, 92.30, 2.80, 5.50, 13.60, 90.20),
('a0000000-0000-0000-0000-000000000003'::uuid, '2024-2025', 'S1', 320, NULL, 93.00, NULL, NULL, NULL, NULL);

INSERT INTO kpi_employment_summary (faculty_id, cohort_year, survey_year, total_graduates, employability_rate, avg_days_to_hire, national_partner_rate, intl_partner_rate, field_match_rate) VALUES
('a0000000-0000-0000-0000-000000000001'::uuid, 2023, 2024, 60, 88.30, 75, 60.00, 40.00, 82.00),
('a0000000-0000-0000-0000-000000000002'::uuid, 2023, 2024, 100, 76.50, 105, 70.00, 30.00, 70.00),
('a0000000-0000-0000-0000-000000000003'::uuid, 2023, 2024, 85, 91.20, 55, 55.00, 45.00, 88.00);

INSERT INTO kpi_finance_summary (faculty_id, fiscal_year, total_allocated, total_consumed, execution_rate, cost_per_student, dept_spend_json) VALUES
('a0000000-0000-0000-0000-000000000001'::uuid, 2024, 1200000.00, 1000000.00, 83.33, 5128.21, '{"Génie Informatique": 720000, "Biotechnologie": 280000}'),
('a0000000-0000-0000-0000-000000000002'::uuid, 2024, 1350000.00, 1210000.00, 89.63, 3549.85, '{"Mathématiques": 900000, "Physique": 310000}'),
('a0000000-0000-0000-0000-000000000003'::uuid, 2024, 1600000.00, 1400000.00, 87.50, 4375.00, '{"Génie Civil": 980000, "Génie Électrique": 420000}');

INSERT INTO kpi_esg_summary (faculty_id, year, total_energy_kwh, total_co2_kg, recycling_rate, green_commute_pct, accessibility_index) VALUES
('a0000000-0000-0000-0000-000000000001'::uuid, 2024, 480000.00, 340000.00, 42.00, 65.50, 8.00),
('a0000000-0000-0000-0000-000000000002'::uuid, 2024, 850000.00, 680000.00, 32.50, 58.00, 5.80),
('a0000000-0000-0000-0000-000000000003'::uuid, 2024, 650000.00, 450000.00, 45.70, 72.00, 8.50);

INSERT INTO kpi_hr_summary (faculty_id, academic_year, teaching_headcount, admin_headcount, total_headcount, absenteeism_rate, avg_training_hrs, avg_teaching_load_hrs, turnover_rate) VALUES
('a0000000-0000-0000-0000-000000000001'::uuid, '2023-2024', 48, 22, 70, 3.80, 22.00, 8.50, 2.80),
('a0000000-0000-0000-0000-000000000002'::uuid, '2023-2024', 85, 38, 123, 4.50, 18.00, 10.00, 3.50),
('a0000000-0000-0000-0000-000000000003'::uuid, '2023-2024', 72, 30, 102, 3.20, 25.00, 9.50, 2.20);

INSERT INTO kpi_research_summary (faculty_id, year, publication_count, intl_pub_count, active_projects, total_funding, patents_filed, academic_partners) VALUES
('a0000000-0000-0000-0000-000000000001'::uuid, 2024, 32, 24, 2, 430000.00, 1, 6),
('a0000000-0000-0000-0000-000000000002'::uuid, 2024, 45, 35, 1, 150000.00, 0, 5),
('a0000000-0000-0000-0000-000000000003'::uuid, 2024, 28, 20, 2, 295000.00, 1, 4);

INSERT INTO kpi_infra_summary (faculty_id, semester, occupancy_rate, it_availability_rate, equipment_condition_good_pct, active_works, maintenance_backlog) VALUES
('a0000000-0000-0000-0000-000000000001'::uuid, '2024-S1', 78.00, 88.00, 80.00, 1, 1),
('a0000000-0000-0000-0000-000000000002'::uuid, '2024-S1', 71.50, 82.00, 70.00, 2, 3),
('a0000000-0000-0000-0000-000000000003'::uuid, '2024-S1', 82.00, 92.00, 88.00, 1, 0);

INSERT INTO kpi_partnership_summary (faculty_id, academic_year, active_agreements, students_outgoing, students_incoming, intl_projects, network_size) VALUES
('a0000000-0000-0000-0000-000000000001'::uuid, '2023-2024', 2, 8, 3, 1, 2),
('a0000000-0000-0000-0000-000000000002'::uuid, '2023-2024', 2, 4, 2, 1, 2),
('a0000000-0000-0000-0000-000000000003'::uuid, '2023-2024', 1, 5, 1, 1, 3);

SELECT 'Part 3 seeded OK — All done!' AS status;
