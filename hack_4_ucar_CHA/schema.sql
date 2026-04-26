-- =============================================================================
-- FACULTY KPI DATABASE MODEL — schema.sql
-- PostgreSQL 15+
-- Domains: Academic · Employment · Finance · ESG · HR · Research
--          Infrastructure · Partnerships
-- Pattern : Star schema — fact tables + dimension tables + kpi_*_summary views
-- =============================================================================

-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- =============================================================================
-- SHARED DIMENSION TABLES
-- Referenced across all domains
-- =============================================================================

CREATE TABLE dim_faculty (
    faculty_id        UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_name      VARCHAR(200) NOT NULL,
    dean_name         VARCHAR(150),
    established_year  INT,
    city              VARCHAR(100),
    country           VARCHAR(100) DEFAULT 'Tunisia',
    created_at        TIMESTAMP   NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMP   NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE dim_faculty IS 'Top-level faculty entity — root of all domain relationships';

-- -----------------------------------------------------------------------------

CREATE TABLE dim_department (
    department_id     UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id) ON DELETE CASCADE,
    dept_name         VARCHAR(200) NOT NULL,
    head_staff_id     UUID,                          -- FK set after dim_staff creation
    created_at        TIMESTAMP   NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE dim_department IS 'Department within a faculty';
CREATE INDEX idx_dept_faculty ON dim_department(faculty_id);

-- -----------------------------------------------------------------------------

CREATE TABLE dim_program (
    program_id        UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id) ON DELETE CASCADE,
    program_name      VARCHAR(200) NOT NULL,
    degree_level      VARCHAR(50)  NOT NULL CHECK (degree_level IN ('Licence','Master','Doctorat','Ingénieur','BTS','DUT','Other')),
    duration_years    INT          NOT NULL DEFAULT 3,
    is_active         BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE dim_program IS 'Academic program / degree track offered by the faculty';
CREATE INDEX idx_program_faculty ON dim_program(faculty_id);

-- -----------------------------------------------------------------------------

CREATE TABLE dim_course (
    course_id         UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    program_id        UUID        NOT NULL REFERENCES dim_program(program_id) ON DELETE CASCADE,
    course_code       VARCHAR(30)  NOT NULL UNIQUE,
    course_name       VARCHAR(200) NOT NULL,
    credits           INT          NOT NULL DEFAULT 3,
    semester          INT          NOT NULL CHECK (semester BETWEEN 1 AND 10),
    is_mandatory      BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE dim_course IS 'Individual course within a program';
CREATE INDEX idx_course_program ON dim_course(program_id);

-- -----------------------------------------------------------------------------

CREATE TABLE dim_academic_year (
    year_id           UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    label             VARCHAR(20)  NOT NULL UNIQUE,  -- e.g. '2024-2025'
    start_date        DATE         NOT NULL,
    end_date          DATE         NOT NULL,
    is_current        BOOLEAN      NOT NULL DEFAULT FALSE
);
COMMENT ON TABLE dim_academic_year IS 'Academic year calendar reference';


-- =============================================================================
-- DOMAIN 1 — ACADEMIC
-- KPIs: Academic success rate · Attendance rate · Grade repetition rate
--        Dropout rate · Pedagogical progression · Exam results
-- =============================================================================

CREATE TABLE dim_student (
    student_id        UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    program_id        UUID        NOT NULL REFERENCES dim_program(program_id),
    student_code      VARCHAR(30)  NOT NULL UNIQUE,
    full_name         VARCHAR(200) NOT NULL,
    date_of_birth     DATE,
    gender            VARCHAR(20),
    cohort_year       INT          NOT NULL,
    nationality       VARCHAR(100),
    enrollment_status VARCHAR(30)  NOT NULL DEFAULT 'active'
                      CHECK (enrollment_status IN ('active','graduated','dropped_out','suspended','transferred')),
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE dim_student IS 'Student master record';
CREATE INDEX idx_student_faculty   ON dim_student(faculty_id);
CREATE INDEX idx_student_program   ON dim_student(program_id);
CREATE INDEX idx_student_cohort    ON dim_student(cohort_year);
CREATE INDEX idx_student_status    ON dim_student(enrollment_status);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_attendance (
    record_id         UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id        UUID        NOT NULL REFERENCES dim_student(student_id),
    course_id         UUID        NOT NULL REFERENCES dim_course(course_id),
    session_date      DATE         NOT NULL,
    slot              VARCHAR(20),                        -- e.g. 'AM1','PM2'
    status            VARCHAR(20)  NOT NULL
                      CHECK (status IN ('present','absent','justified','late')),
    academic_year     VARCHAR(20)  NOT NULL,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Attendance rate = COUNT(present) / COUNT(*) per student/course/period
COMMENT ON TABLE fact_attendance IS 'Per-session attendance record — drives attendance rate KPI';
CREATE INDEX idx_att_student       ON fact_attendance(student_id);
CREATE INDEX idx_att_course        ON fact_attendance(course_id);
CREATE INDEX idx_att_date          ON fact_attendance(session_date);
CREATE INDEX idx_att_year          ON fact_attendance(academic_year);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_grades (
    grade_id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id        UUID        NOT NULL REFERENCES dim_student(student_id),
    course_id         UUID        NOT NULL REFERENCES dim_course(course_id),
    semester          VARCHAR(20)  NOT NULL,
    academic_year     VARCHAR(20)  NOT NULL,
    midterm_score     DECIMAL(5,2),
    final_score       DECIMAL(5,2),
    continuous_score  DECIMAL(5,2),
    overall_score     DECIMAL(5,2) GENERATED ALWAYS AS (
                        COALESCE(final_score * 0.6 + COALESCE(midterm_score,0) * 0.2 + COALESCE(continuous_score,0) * 0.2, final_score)
                      ) STORED,
    grade_letter      CHAR(2),
    is_pass           BOOLEAN,
    is_repeat         BOOLEAN      NOT NULL DEFAULT FALSE,
    attempt_number    INT          NOT NULL DEFAULT 1,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Exam results (avg score), Grade repetition rate (is_repeat = TRUE / total)
COMMENT ON TABLE fact_grades IS 'Grade record per student per course — drives exam results & repetition KPIs';
CREATE INDEX idx_grades_student    ON fact_grades(student_id);
CREATE INDEX idx_grades_course     ON fact_grades(course_id);
CREATE INDEX idx_grades_year       ON fact_grades(academic_year);
CREATE INDEX idx_grades_repeat     ON fact_grades(is_repeat) WHERE is_repeat = TRUE;

-- -----------------------------------------------------------------------------

CREATE TABLE fact_enrollment (
    enrollment_id     UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id        UUID        NOT NULL REFERENCES dim_student(student_id),
    program_id        UUID        NOT NULL REFERENCES dim_program(program_id),
    academic_year     VARCHAR(20)  NOT NULL,
    status            VARCHAR(30)  NOT NULL
                      CHECK (status IN ('enrolled','completed_year','graduated','dropped_out','on_leave','transferred')),
    dropout_reason    VARCHAR(200),
    progression_level INT          NOT NULL DEFAULT 1,   -- academic year level: 1,2,3…
    gpa               DECIMAL(4,2),
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Dropout rate = COUNT(dropped_out) / COUNT(*); Pedagogical progression = avg progression_level delta
COMMENT ON TABLE fact_enrollment IS 'Annual enrollment status — drives dropout rate & pedagogical progression KPIs';
CREATE INDEX idx_enroll_student    ON fact_enrollment(student_id);
CREATE INDEX idx_enroll_year       ON fact_enrollment(academic_year);
CREATE INDEX idx_enroll_status     ON fact_enrollment(status);

-- -----------------------------------------------------------------------------

CREATE TABLE kpi_academic_summary (
    summary_id        UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    academic_year     VARCHAR(20)  NOT NULL,
    semester          VARCHAR(10),
    -- KPI columns
    total_students        INT,
    success_rate          DECIMAL(5,2),   -- % students passing all courses
    attendance_rate       DECIMAL(5,2),   -- % sessions attended
    dropout_rate          DECIMAL(5,2),   -- % students who dropped out
    repetition_rate       DECIMAL(5,2),   -- % grades that are repeats
    avg_grade             DECIMAL(5,2),   -- mean overall score
    progression_rate      DECIMAL(5,2),   -- % students advancing to next level
    computed_at           TIMESTAMP    NOT NULL DEFAULT NOW(),
    UNIQUE (faculty_id, academic_year, semester)
);
COMMENT ON TABLE kpi_academic_summary IS 'Pre-aggregated academic KPIs — refreshed nightly';
CREATE INDEX idx_kpi_acad_faculty  ON kpi_academic_summary(faculty_id);
CREATE INDEX idx_kpi_acad_year     ON kpi_academic_summary(academic_year);


-- =============================================================================
-- DOMAIN 2 — EMPLOYMENT
-- KPIs: Employability rate · Time to employment post-graduation
--        National partnership rate · International partnership rate
-- =============================================================================

CREATE TABLE dim_graduate (
    graduate_id       UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id        UUID        NOT NULL REFERENCES dim_student(student_id),
    graduation_year   INT          NOT NULL,
    program_id        UUID        NOT NULL REFERENCES dim_program(program_id),
    final_gpa         DECIMAL(4,2),
    graduation_date   DATE,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE dim_graduate IS 'Graduate record — linked to student, feeds employment KPIs';
CREATE INDEX idx_grad_student      ON dim_graduate(student_id);
CREATE INDEX idx_grad_year         ON dim_graduate(graduation_year);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_employment_outcome (
    outcome_id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    graduate_id           UUID        NOT NULL REFERENCES dim_graduate(graduate_id),
    survey_year           INT          NOT NULL,
    employed_within_6m    BOOLEAN,
    employed_within_12m   BOOLEAN,
    days_to_employment    INT,
    employer_name         VARCHAR(200),
    employer_sector       VARCHAR(100),
    employer_country      VARCHAR(100),
    employment_type       VARCHAR(50)  CHECK (employment_type IN ('permanent','fixed_term','self_employed','public','internship','unemployed','further_study')),
    salary_range          VARCHAR(50),
    is_field_related      BOOLEAN,
    created_at            TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Employability rate = COUNT(employed_within_12m) / COUNT(*); Avg days_to_employment
COMMENT ON TABLE fact_employment_outcome IS 'Graduate employment survey — drives employability & time-to-hire KPIs';
CREATE INDEX idx_emp_graduate      ON fact_employment_outcome(graduate_id);
CREATE INDEX idx_emp_survey_year   ON fact_employment_outcome(survey_year);

-- -----------------------------------------------------------------------------

CREATE TABLE dim_employer_partner (
    partner_id        UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    partner_name      VARCHAR(200) NOT NULL,
    country           VARCHAR(100) NOT NULL,
    is_international  BOOLEAN      NOT NULL DEFAULT FALSE,
    sector            VARCHAR(100),
    agreement_start   DATE,
    agreement_end     DATE,
    agreement_type    VARCHAR(100),
    is_active         BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: National partner rate, International partner rate
COMMENT ON TABLE dim_employer_partner IS 'Employer/industry partnership — drives partnership rate KPIs';
CREATE INDEX idx_emppart_faculty   ON dim_employer_partner(faculty_id);
CREATE INDEX idx_emppart_intl      ON dim_employer_partner(is_international);

-- -----------------------------------------------------------------------------

CREATE TABLE kpi_employment_summary (
    summary_id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id            UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    cohort_year           INT          NOT NULL,
    survey_year           INT          NOT NULL,
    total_graduates       INT,
    employability_rate    DECIMAL(5,2),
    avg_days_to_hire      INT,
    national_partner_rate DECIMAL(5,2),
    intl_partner_rate     DECIMAL(5,2),
    field_match_rate      DECIMAL(5,2),
    computed_at           TIMESTAMP    NOT NULL DEFAULT NOW(),
    UNIQUE (faculty_id, cohort_year, survey_year)
);
COMMENT ON TABLE kpi_employment_summary IS 'Pre-aggregated employment KPIs';
CREATE INDEX idx_kpi_emp_faculty   ON kpi_employment_summary(faculty_id);


-- =============================================================================
-- DOMAIN 3 — FINANCE
-- KPIs: Allocated vs consumed budget · Cost per student
--        Budget execution rate · Spending by department
-- =============================================================================

CREATE TABLE dim_budget_category (
    category_id       UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    category_name     VARCHAR(150) NOT NULL,
    parent_category_id UUID        REFERENCES dim_budget_category(category_id),
    type              VARCHAR(50)  NOT NULL CHECK (type IN ('operational','capital','personnel','research','infrastructure','other')),
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE dim_budget_category IS 'Hierarchical budget classification tree';

-- -----------------------------------------------------------------------------

CREATE TABLE fact_budget (
    budget_id         UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    department_id     UUID        NOT NULL REFERENCES dim_department(department_id),
    category_id       UUID        NOT NULL REFERENCES dim_budget_category(category_id),
    fiscal_year       INT          NOT NULL,
    allocated_amount  DECIMAL(15,2) NOT NULL DEFAULT 0,
    consumed_amount   DECIMAL(15,2) NOT NULL DEFAULT 0,
    execution_rate    DECIMAL(5,2)  GENERATED ALWAYS AS (
                        CASE WHEN allocated_amount > 0
                             THEN ROUND((consumed_amount / allocated_amount) * 100, 2)
                             ELSE 0 END
                      ) STORED,
    approved_by       VARCHAR(150),
    approved_date     DATE,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Budget execution rate (execution_rate column), Allocated vs consumed
COMMENT ON TABLE fact_budget IS 'Budget allocation record — drives execution rate & allocated vs consumed KPIs';
CREATE INDEX idx_budget_faculty    ON fact_budget(faculty_id);
CREATE INDEX idx_budget_dept       ON fact_budget(department_id);
CREATE INDEX idx_budget_year       ON fact_budget(fiscal_year);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_expenditure (
    expense_id        UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    department_id     UUID        NOT NULL REFERENCES dim_department(department_id),
    category_id       UUID        NOT NULL REFERENCES dim_budget_category(category_id),
    amount            DECIMAL(15,2) NOT NULL,
    expense_date      DATE         NOT NULL,
    fiscal_year       INT          NOT NULL,
    description       TEXT,
    vendor            VARCHAR(200),
    invoice_ref       VARCHAR(100),
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Spending by department, Cost per student (total spend / enrolled students)
COMMENT ON TABLE fact_expenditure IS 'Actual expenditure record — drives spending by dept & cost-per-student KPIs';
CREATE INDEX idx_exp_faculty       ON fact_expenditure(faculty_id);
CREATE INDEX idx_exp_dept          ON fact_expenditure(department_id);
CREATE INDEX idx_exp_year          ON fact_expenditure(fiscal_year);
CREATE INDEX idx_exp_date          ON fact_expenditure(expense_date);

-- -----------------------------------------------------------------------------

CREATE TABLE kpi_finance_summary (
    summary_id        UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    fiscal_year       INT          NOT NULL,
    total_allocated   DECIMAL(15,2),
    total_consumed    DECIMAL(15,2),
    execution_rate    DECIMAL(5,2),
    cost_per_student  DECIMAL(10,2),
    dept_spend_json   JSONB,                          -- { dept_id: amount, ... }
    computed_at       TIMESTAMP    NOT NULL DEFAULT NOW(),
    UNIQUE (faculty_id, fiscal_year)
);
COMMENT ON TABLE kpi_finance_summary IS 'Pre-aggregated finance KPIs';
CREATE INDEX idx_kpi_fin_faculty   ON kpi_finance_summary(faculty_id);


-- =============================================================================
-- DOMAIN 4 — ESG / CSR
-- KPIs: Energy consumption · Carbon footprint · Recycling rate
--        Sustainable mobility · Campus accessibility
-- =============================================================================

CREATE TABLE dim_facility (
    facility_id           UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id            UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    name                  VARCHAR(200) NOT NULL,
    type                  VARCHAR(50)  NOT NULL CHECK (type IN ('building','lab','library','sports','admin','parking','outdoor')),
    area_sqm              INT,
    construction_year     INT,
    accessibility_score   DECIMAL(4,2) CHECK (accessibility_score BETWEEN 0 AND 10),
    has_elevator          BOOLEAN      NOT NULL DEFAULT FALSE,
    wheelchair_access     BOOLEAN      NOT NULL DEFAULT FALSE,
    parking_spaces        INT,
    created_at            TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE dim_facility IS 'Physical campus facility — base for ESG & infrastructure domains';
CREATE INDEX idx_facility_faculty  ON dim_facility(faculty_id);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_energy (
    record_id         UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    facility_id       UUID        NOT NULL REFERENCES dim_facility(facility_id),
    month             DATE         NOT NULL,           -- first day of month
    electricity_kwh   DECIMAL(12,2) NOT NULL DEFAULT 0,
    gas_kwh           DECIMAL(12,2) NOT NULL DEFAULT 0,
    solar_kwh         DECIMAL(12,2) NOT NULL DEFAULT 0,
    total_kwh         DECIMAL(12,2) GENERATED ALWAYS AS (electricity_kwh + gas_kwh - solar_kwh) STORED,
    co2_kg            DECIMAL(12,2),                  -- total CO2 equivalent
    cost_tnd          DECIMAL(10,2),
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW(),
    UNIQUE (facility_id, month)
);
-- KPI: Energy consumption (total_kwh), Carbon footprint (co2_kg)
COMMENT ON TABLE fact_energy IS 'Monthly energy readings — drives energy & carbon footprint KPIs';
CREATE INDEX idx_energy_facility   ON fact_energy(facility_id);
CREATE INDEX idx_energy_month      ON fact_energy(month);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_waste (
    record_id         UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    facility_id       UUID        NOT NULL REFERENCES dim_facility(facility_id),
    month             DATE         NOT NULL,
    total_waste_kg    DECIMAL(10,2) NOT NULL DEFAULT 0,
    recycled_kg       DECIMAL(10,2) NOT NULL DEFAULT 0,
    composted_kg      DECIMAL(10,2) NOT NULL DEFAULT 0,
    hazardous_kg      DECIMAL(10,2) NOT NULL DEFAULT 0,
    recycling_rate    DECIMAL(5,2)  GENERATED ALWAYS AS (
                        CASE WHEN total_waste_kg > 0
                             THEN ROUND(((recycled_kg + composted_kg) / total_waste_kg) * 100, 2)
                             ELSE 0 END
                      ) STORED,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW(),
    UNIQUE (facility_id, month)
);
-- KPI: Recycling rate (recycling_rate column)
COMMENT ON TABLE fact_waste IS 'Monthly waste tracking — drives recycling rate KPI';
CREATE INDEX idx_waste_facility    ON fact_waste(facility_id);
CREATE INDEX idx_waste_month       ON fact_waste(month);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_mobility (
    record_id         UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    survey_year       INT          NOT NULL,
    respondent_type   VARCHAR(20)  NOT NULL CHECK (respondent_type IN ('student','staff','admin')),
    transport_mode    VARCHAR(50)  NOT NULL CHECK (transport_mode IN ('car_solo','car_shared','bus','metro','cycling','walking','motorcycle','remote','other')),
    is_sustainable    BOOLEAN      GENERATED ALWAYS AS (
                        transport_mode IN ('bus','metro','cycling','walking','car_shared','remote')
                      ) STORED,
    respondent_count  INT          NOT NULL DEFAULT 1,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Sustainable mobility = SUM(respondent_count WHERE is_sustainable) / SUM(respondent_count)
COMMENT ON TABLE fact_mobility IS 'Commute survey data — drives sustainable mobility KPI';
CREATE INDEX idx_mobility_faculty  ON fact_mobility(faculty_id);
CREATE INDEX idx_mobility_year     ON fact_mobility(survey_year);

-- -----------------------------------------------------------------------------

CREATE TABLE kpi_esg_summary (
    summary_id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id            UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    year                  INT          NOT NULL,
    total_energy_kwh      DECIMAL(14,2),
    total_co2_kg          DECIMAL(14,2),
    recycling_rate        DECIMAL(5,2),
    green_commute_pct     DECIMAL(5,2),
    accessibility_index   DECIMAL(4,2),
    computed_at           TIMESTAMP    NOT NULL DEFAULT NOW(),
    UNIQUE (faculty_id, year)
);
COMMENT ON TABLE kpi_esg_summary IS 'Pre-aggregated ESG/CSR KPIs';
CREATE INDEX idx_kpi_esg_faculty   ON kpi_esg_summary(faculty_id);


-- =============================================================================
-- DOMAIN 5 — HR
-- KPIs: Teaching/administrative headcount · Absenteeism rate
--        Training completed · Teaching load · Team stability
-- =============================================================================

CREATE TABLE dim_staff (
    staff_id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    department_id     UUID        REFERENCES dim_department(department_id),
    staff_code        VARCHAR(30)  NOT NULL UNIQUE,
    full_name         VARCHAR(200) NOT NULL,
    role_type         VARCHAR(30)  NOT NULL CHECK (role_type IN ('teaching','administrative','research','technical','management')),
    contract_type     VARCHAR(30)  NOT NULL CHECK (contract_type IN ('permanent','fixed_term','part_time','visiting','external')),
    hire_date         DATE         NOT NULL,
    end_date          DATE,
    grade             VARCHAR(50),
    is_active         BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Teaching/admin headcount = COUNT(*) GROUP BY role_type
COMMENT ON TABLE dim_staff IS 'Staff master record — drives headcount & team stability KPIs';
CREATE INDEX idx_staff_faculty     ON dim_staff(faculty_id);
CREATE INDEX idx_staff_dept        ON dim_staff(department_id);
CREATE INDEX idx_staff_role        ON dim_staff(role_type);
CREATE INDEX idx_staff_active      ON dim_staff(is_active) WHERE is_active = TRUE;

-- Add deferred FK for department head
ALTER TABLE dim_department
    ADD CONSTRAINT fk_dept_head FOREIGN KEY (head_staff_id)
    REFERENCES dim_staff(staff_id) DEFERRABLE INITIALLY DEFERRED;

-- -----------------------------------------------------------------------------

CREATE TABLE fact_attendance_hr (
    record_id         UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    staff_id          UUID        NOT NULL REFERENCES dim_staff(staff_id),
    month             DATE         NOT NULL,           -- first day of month
    working_days      INT          NOT NULL,
    days_present      INT          NOT NULL,
    days_absent       INT          NOT NULL,
    absence_reason    VARCHAR(50)  CHECK (absence_reason IN ('sick','personal','training','official','unjustified','remote','other')),
    absenteeism_rate  DECIMAL(5,2) GENERATED ALWAYS AS (
                        CASE WHEN working_days > 0
                             THEN ROUND((days_absent::DECIMAL / working_days) * 100, 2)
                             ELSE 0 END
                      ) STORED,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW(),
    UNIQUE (staff_id, month)
);
-- KPI: Absenteeism rate (absenteeism_rate column)
COMMENT ON TABLE fact_attendance_hr IS 'Monthly staff attendance — drives absenteeism rate KPI';
CREATE INDEX idx_hr_att_staff      ON fact_attendance_hr(staff_id);
CREATE INDEX idx_hr_att_month      ON fact_attendance_hr(month);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_training (
    training_id       UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    staff_id          UUID        NOT NULL REFERENCES dim_staff(staff_id),
    training_name     VARCHAR(200) NOT NULL,
    type              VARCHAR(50)  NOT NULL CHECK (type IN ('pedagogical','technical','management','research','digital','language','other')),
    provider          VARCHAR(200),
    hours             DECIMAL(6,2) NOT NULL,
    completion_date   DATE         NOT NULL,
    is_certified      BOOLEAN      NOT NULL DEFAULT FALSE,
    academic_year     VARCHAR(20)  NOT NULL,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Training completed = SUM(hours) / headcount per year
COMMENT ON TABLE fact_training IS 'Staff training records — drives training completed KPI';
CREATE INDEX idx_training_staff    ON fact_training(staff_id);
CREATE INDEX idx_training_year     ON fact_training(academic_year);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_teaching_load (
    record_id         UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    staff_id          UUID        NOT NULL REFERENCES dim_staff(staff_id),
    academic_year     VARCHAR(20)  NOT NULL,
    semester          VARCHAR(10),
    courses_count     INT          NOT NULL DEFAULT 0,
    hours_per_week    DECIMAL(5,2) NOT NULL DEFAULT 0,
    total_hours       DECIMAL(7,2),
    student_count     INT,
    research_hours    DECIMAL(5,2) NOT NULL DEFAULT 0,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW(),
    UNIQUE (staff_id, academic_year, semester)
);
-- KPI: Teaching load = avg hours_per_week per teaching staff
COMMENT ON TABLE fact_teaching_load IS 'Semester teaching load allocation — drives teaching load KPI';
CREATE INDEX idx_load_staff        ON fact_teaching_load(staff_id);
CREATE INDEX idx_load_year         ON fact_teaching_load(academic_year);

-- -----------------------------------------------------------------------------

CREATE TABLE kpi_hr_summary (
    summary_id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id            UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    academic_year         VARCHAR(20)  NOT NULL,
    teaching_headcount    INT,
    admin_headcount       INT,
    total_headcount       INT,
    absenteeism_rate      DECIMAL(5,2),
    avg_training_hrs      DECIMAL(6,2),
    avg_teaching_load_hrs DECIMAL(5,2),
    turnover_rate         DECIMAL(5,2),
    computed_at           TIMESTAMP    NOT NULL DEFAULT NOW(),
    UNIQUE (faculty_id, academic_year)
);
COMMENT ON TABLE kpi_hr_summary IS 'Pre-aggregated HR KPIs';
CREATE INDEX idx_kpi_hr_faculty    ON kpi_hr_summary(faculty_id);


-- =============================================================================
-- DOMAIN 6 — RESEARCH
-- KPIs: Number of publications · Active projects · Funding secured
--        Academic partnerships · Patents filed
-- =============================================================================

CREATE TABLE dim_researcher (
    researcher_id     UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    staff_id          UUID        NOT NULL UNIQUE REFERENCES dim_staff(staff_id),
    h_index           INT          NOT NULL DEFAULT 0,
    research_domain   VARCHAR(150),
    research_lab      VARCHAR(200),
    is_phd_supervisor BOOLEAN      NOT NULL DEFAULT FALSE,
    orcid_id          VARCHAR(30),
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE dim_researcher IS 'Researcher profile — links staff to research activities';
CREATE INDEX idx_researcher_staff  ON dim_researcher(staff_id);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_publication (
    pub_id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    researcher_id     UUID        NOT NULL REFERENCES dim_researcher(researcher_id),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    title             TEXT         NOT NULL,
    pub_type          VARCHAR(50)  NOT NULL CHECK (pub_type IN ('journal_article','conference_paper','book_chapter','book','thesis','report','patent_pub','other')),
    publication_year  INT          NOT NULL,
    journal_or_venue  VARCHAR(300),
    doi               VARCHAR(200),
    indexed_in        VARCHAR(100),  -- e.g. 'Scopus','WoS','DBLP'
    is_international  BOOLEAN      NOT NULL DEFAULT FALSE,
    citation_count    INT          NOT NULL DEFAULT 0,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Number of publications = COUNT(*) per faculty/year
COMMENT ON TABLE fact_publication IS 'Research publication record — drives publications count KPI';
CREATE INDEX idx_pub_researcher    ON fact_publication(researcher_id);
CREATE INDEX idx_pub_faculty       ON fact_publication(faculty_id);
CREATE INDEX idx_pub_year          ON fact_publication(publication_year);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_research_project (
    project_id        UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    title             VARCHAR(300) NOT NULL,
    status            VARCHAR(30)  NOT NULL CHECK (status IN ('proposed','active','completed','cancelled','suspended')),
    start_date        DATE         NOT NULL,
    end_date          DATE,
    funding_amount    DECIMAL(15,2) NOT NULL DEFAULT 0,
    funding_source    VARCHAR(200),
    funding_type      VARCHAR(50)  CHECK (funding_type IN ('national','european','bilateral','private','internal','other')),
    is_international  BOOLEAN      NOT NULL DEFAULT FALSE,
    lead_researcher_id UUID        REFERENCES dim_researcher(researcher_id),
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Active projects = COUNT(*) WHERE status = 'active'; Funding secured = SUM(funding_amount)
COMMENT ON TABLE fact_research_project IS 'Research project record — drives active projects & funding KPIs';
CREATE INDEX idx_proj_faculty      ON fact_research_project(faculty_id);
CREATE INDEX idx_proj_status       ON fact_research_project(status);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_patent (
    patent_id         UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    researcher_id     UUID        NOT NULL REFERENCES dim_researcher(researcher_id),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    title             VARCHAR(300) NOT NULL,
    filing_date       DATE         NOT NULL,
    grant_date        DATE,
    status            VARCHAR(30)  NOT NULL CHECK (status IN ('filed','pending','granted','rejected','abandoned')),
    patent_office     VARCHAR(100),  -- e.g. 'INNORPI','EPO','USPTO'
    patent_number     VARCHAR(100),
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Patents filed = COUNT(*) per year
COMMENT ON TABLE fact_patent IS 'Patent filings — drives patents filed KPI';
CREATE INDEX idx_patent_researcher ON fact_patent(researcher_id);
CREATE INDEX idx_patent_faculty    ON fact_patent(faculty_id);
CREATE INDEX idx_patent_year       ON fact_patent ((EXTRACT(YEAR FROM filing_date)::INT));

-- -----------------------------------------------------------------------------

CREATE TABLE fact_academic_partnership_research (
    link_id           UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id        UUID        NOT NULL REFERENCES fact_research_project(project_id),
    partner_name      VARCHAR(200) NOT NULL,
    partner_country   VARCHAR(100),
    is_international  BOOLEAN      NOT NULL DEFAULT FALSE,
    role              VARCHAR(100),  -- e.g. 'lead','co-investigator','funder'
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Academic partnerships = COUNT(DISTINCT partner_name) per faculty/year
COMMENT ON TABLE fact_academic_partnership_research IS 'Research collaboration links — drives academic partnerships KPI';

-- -----------------------------------------------------------------------------

CREATE TABLE kpi_research_summary (
    summary_id        UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    year              INT          NOT NULL,
    publication_count INT,
    intl_pub_count    INT,
    active_projects   INT,
    total_funding     DECIMAL(15,2),
    patents_filed     INT,
    academic_partners INT,
    computed_at       TIMESTAMP    NOT NULL DEFAULT NOW(),
    UNIQUE (faculty_id, year)
);
COMMENT ON TABLE kpi_research_summary IS 'Pre-aggregated research KPIs';
CREATE INDEX idx_kpi_res_faculty   ON kpi_research_summary(faculty_id);


-- =============================================================================
-- DOMAIN 7 — INFRASTRUCTURE
-- KPIs: Classroom occupancy rate · IT equipment status
--        Equipment availability · Ongoing works
-- =============================================================================

CREATE TABLE dim_room (
    room_id           UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    facility_id       UUID        NOT NULL REFERENCES dim_facility(facility_id),
    room_code         VARCHAR(30)  NOT NULL UNIQUE,
    room_type         VARCHAR(50)  NOT NULL CHECK (room_type IN ('lecture_hall','classroom','lab','seminar','office','meeting','amphitheater','study')),
    capacity          INT          NOT NULL,
    floor             INT,
    has_projector     BOOLEAN      NOT NULL DEFAULT FALSE,
    has_smartboard    BOOLEAN      NOT NULL DEFAULT FALSE,
    has_ac            BOOLEAN      NOT NULL DEFAULT FALSE,
    is_accessible     BOOLEAN      NOT NULL DEFAULT FALSE,
    is_active         BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE dim_room IS 'Physical room/space inventory — base for occupancy KPI';
CREATE INDEX idx_room_facility     ON dim_room(facility_id);
CREATE INDEX idx_room_type         ON dim_room(room_type);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_room_usage (
    usage_id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    room_id           UUID        NOT NULL REFERENCES dim_room(room_id),
    usage_date        DATE         NOT NULL,
    slot              VARCHAR(20)  NOT NULL,            -- e.g. '08:00-10:00'
    is_occupied       BOOLEAN      NOT NULL DEFAULT FALSE,
    actual_attendees  INT,
    purpose           VARCHAR(50)  CHECK (purpose IN ('course','exam','meeting','event','study','other')),
    booked_by         UUID         REFERENCES dim_staff(staff_id),
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Classroom occupancy rate = COUNT(is_occupied=TRUE) / COUNT(*) per period
COMMENT ON TABLE fact_room_usage IS 'Room booking & usage log — drives occupancy rate KPI';
CREATE INDEX idx_roomuse_room      ON fact_room_usage(room_id);
CREATE INDEX idx_roomuse_date      ON fact_room_usage(usage_date);
CREATE INDEX idx_roomuse_occupied  ON fact_room_usage(is_occupied);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_it_equipment (
    equipment_id      UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    facility_id       UUID        NOT NULL REFERENCES dim_facility(facility_id),
    equipment_type    VARCHAR(80)  NOT NULL CHECK (equipment_type IN ('computer','projector','server','network','printer','smartboard','audio_visual','lab_device','other')),
    brand             VARCHAR(100),
    model             VARCHAR(100),
    serial_number     VARCHAR(100),
    purchase_date     DATE,
    warranty_end      DATE,
    condition         VARCHAR(20)  NOT NULL DEFAULT 'good'
                      CHECK (condition IN ('new','good','fair','needs_repair','out_of_service')),
    is_available      BOOLEAN      NOT NULL DEFAULT TRUE,
    last_maintenance  DATE,
    next_maintenance  DATE,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: IT equipment status (condition distribution); Equipment availability (is_available rate)
COMMENT ON TABLE fact_it_equipment IS 'IT asset inventory — drives equipment status & availability KPIs';
CREATE INDEX idx_iteq_facility     ON fact_it_equipment(facility_id);
CREATE INDEX idx_iteq_condition    ON fact_it_equipment(condition);
CREATE INDEX idx_iteq_available    ON fact_it_equipment(is_available);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_maintenance_work (
    work_id           UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    facility_id       UUID        NOT NULL REFERENCES dim_facility(facility_id),
    description       TEXT         NOT NULL,
    work_type         VARCHAR(50)  NOT NULL CHECK (work_type IN ('repair','renovation','upgrade','preventive','emergency','construction')),
    start_date        DATE         NOT NULL,
    expected_end_date DATE,
    actual_end_date   DATE,
    status            VARCHAR(30)  NOT NULL DEFAULT 'planned'
                      CHECK (status IN ('planned','in_progress','completed','delayed','cancelled')),
    budget_allocated  DECIMAL(12,2),
    budget_spent      DECIMAL(12,2),
    contractor        VARCHAR(200),
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Ongoing works = COUNT(*) WHERE status = 'in_progress'
COMMENT ON TABLE fact_maintenance_work IS 'Maintenance & construction works — drives ongoing works KPI';
CREATE INDEX idx_work_facility     ON fact_maintenance_work(facility_id);
CREATE INDEX idx_work_status       ON fact_maintenance_work(status);

-- -----------------------------------------------------------------------------

CREATE TABLE kpi_infra_summary (
    summary_id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id            UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    semester              VARCHAR(20)  NOT NULL,
    occupancy_rate        DECIMAL(5,2),
    it_availability_rate  DECIMAL(5,2),
    equipment_condition_good_pct DECIMAL(5,2),
    active_works          INT,
    maintenance_backlog   INT,
    computed_at           TIMESTAMP    NOT NULL DEFAULT NOW(),
    UNIQUE (faculty_id, semester)
);
COMMENT ON TABLE kpi_infra_summary IS 'Pre-aggregated infrastructure KPIs';
CREATE INDEX idx_kpi_inf_faculty   ON kpi_infra_summary(faculty_id);


-- =============================================================================
-- DOMAIN 8 — PARTNERSHIPS
-- KPIs: Active agreements · Incoming/outgoing student mobility
--        International projects · Academic networks
-- =============================================================================

CREATE TABLE dim_partner_institution (
    partner_id        UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_name  VARCHAR(300) NOT NULL,
    country           VARCHAR(100) NOT NULL,
    city              VARCHAR(100),
    institution_type  VARCHAR(50)  NOT NULL CHECK (institution_type IN ('university','grande_ecole','research_center','company','ngo','government','other')),
    world_ranking     INT,
    is_active         BOOLEAN      NOT NULL DEFAULT TRUE,
    website           VARCHAR(300),
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE dim_partner_institution IS 'External partner institution master record';
CREATE INDEX idx_pinst_country     ON dim_partner_institution(country);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_agreement (
    agreement_id      UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    partner_id        UUID        NOT NULL REFERENCES dim_partner_institution(partner_id),
    agreement_type    VARCHAR(80)  NOT NULL CHECK (agreement_type IN ('erasmus','mou','cotutelle','double_degree','research','internship','staff_exchange','other')),
    start_date        DATE         NOT NULL,
    end_date          DATE,
    status            VARCHAR(30)  NOT NULL DEFAULT 'active'
                      CHECK (status IN ('active','expired','suspended','pending','terminated')),
    domains_covered   VARCHAR(300),
    is_international  BOOLEAN      GENERATED ALWAYS AS (TRUE) STORED, -- all institutional agreements
    signed_by         VARCHAR(150),
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Active agreements = COUNT(*) WHERE status = 'active'
COMMENT ON TABLE fact_agreement IS 'Formal partnership agreements — drives active agreements KPI';
CREATE INDEX idx_agr_faculty       ON fact_agreement(faculty_id);
CREATE INDEX idx_agr_partner       ON fact_agreement(partner_id);
CREATE INDEX idx_agr_status        ON fact_agreement(status);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_student_mobility (
    mobility_id       UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id        UUID        NOT NULL REFERENCES dim_student(student_id),
    partner_id        UUID        NOT NULL REFERENCES dim_partner_institution(partner_id),
    agreement_id      UUID        REFERENCES fact_agreement(agreement_id),
    direction         VARCHAR(20)  NOT NULL CHECK (direction IN ('outgoing','incoming')),
    program_name      VARCHAR(200),
    academic_year     VARCHAR(20)  NOT NULL,
    start_date        DATE         NOT NULL,
    end_date          DATE,
    duration_weeks    INT,
    funding_source    VARCHAR(200),
    status            VARCHAR(30)  NOT NULL DEFAULT 'completed'
                      CHECK (status IN ('planned','ongoing','completed','cancelled')),
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Incoming/outgoing student mobility = COUNT(*) GROUP BY direction per year
COMMENT ON TABLE fact_student_mobility IS 'Student exchange/mobility record — drives mobility KPI';
CREATE INDEX idx_mob_student       ON fact_student_mobility(student_id);
CREATE INDEX idx_mob_partner       ON fact_student_mobility(partner_id);
CREATE INDEX idx_mob_direction     ON fact_student_mobility(direction);
CREATE INDEX idx_mob_year          ON fact_student_mobility(academic_year);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_intl_project (
    project_id        UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    partner_id        UUID        NOT NULL REFERENCES dim_partner_institution(partner_id),
    title             VARCHAR(300) NOT NULL,
    project_type      VARCHAR(80)  NOT NULL CHECK (project_type IN ('erasmus_plus','horizon','bilateral','tempus','network','joint_degree','other')),
    funding_body      VARCHAR(200),
    start_date        DATE         NOT NULL,
    end_date          DATE,
    status            VARCHAR(30)  NOT NULL DEFAULT 'active'
                      CHECK (status IN ('active','completed','planned','cancelled')),
    budget            DECIMAL(12,2),
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: International projects = COUNT(*) WHERE status = 'active'
COMMENT ON TABLE fact_intl_project IS 'International collaborative projects — drives intl projects KPI';
CREATE INDEX idx_iproj_faculty     ON fact_intl_project(faculty_id);
CREATE INDEX idx_iproj_partner     ON fact_intl_project(partner_id);
CREATE INDEX idx_iproj_status      ON fact_intl_project(status);

-- -----------------------------------------------------------------------------

CREATE TABLE fact_academic_network (
    network_id        UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    network_name      VARCHAR(200) NOT NULL,
    network_type      VARCHAR(80),  -- e.g. 'EUA','AUF','RUFORUM','national'
    membership_start  DATE,
    membership_end    DATE,
    is_active         BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at        TIMESTAMP    NOT NULL DEFAULT NOW()
);
-- KPI: Academic networks = COUNT(*) WHERE is_active
COMMENT ON TABLE fact_academic_network IS 'Academic network memberships — drives academic networks KPI';
CREATE INDEX idx_net_faculty       ON fact_academic_network(faculty_id);

-- -----------------------------------------------------------------------------

CREATE TABLE kpi_partnership_summary (
    summary_id        UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id        UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    academic_year     VARCHAR(20)  NOT NULL,
    active_agreements INT,
    students_outgoing INT,
    students_incoming INT,
    intl_projects     INT,
    network_size      INT,
    computed_at       TIMESTAMP    NOT NULL DEFAULT NOW(),
    UNIQUE (faculty_id, academic_year)
);
COMMENT ON TABLE kpi_partnership_summary IS 'Pre-aggregated partnership KPIs';
CREATE INDEX idx_kpi_par_faculty   ON kpi_partnership_summary(faculty_id);


-- -----------------------------------------------------------------------------

CREATE TABLE kpi_iso_summary (
    summary_id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id            UUID        NOT NULL REFERENCES dim_faculty(faculty_id),
    academic_year         VARCHAR(20)  NOT NULL,
    iso_9001_progress     DECIMAL(5,2),
    iso_21001_progress    DECIMAL(5,2),
    iso_14001_progress    DECIMAL(5,2),
    iso_27001_progress    DECIMAL(5,2),
    steps_completed       INT,
    total_steps           INT,
    audit_score           DECIMAL(5,2),
    non_conformities      INT,
    computed_at           TIMESTAMP    NOT NULL DEFAULT NOW(),
    UNIQUE (faculty_id, academic_year)
);
COMMENT ON TABLE kpi_iso_summary IS 'Pre-aggregated ISO certification KPIs';
CREATE INDEX idx_kpi_iso_faculty    ON kpi_iso_summary(faculty_id);



-- =============================================================================
-- HELPER VIEWS — ready-to-use KPI queries
-- =============================================================================

-- Academic success rate per faculty/year
CREATE VIEW v_kpi_academic_success AS
SELECT
    s.faculty_id,
    e.academic_year,
    COUNT(DISTINCT e.student_id)                              AS total_students,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN e.status = 'completed_year' THEN e.student_id END)
          / NULLIF(COUNT(DISTINCT e.student_id), 0), 2)      AS success_rate_pct,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN e.status = 'dropped_out' THEN e.student_id END)
          / NULLIF(COUNT(DISTINCT e.student_id), 0), 2)      AS dropout_rate_pct
FROM fact_enrollment e
JOIN dim_student s ON s.student_id = e.student_id
GROUP BY s.faculty_id, e.academic_year;
COMMENT ON VIEW v_kpi_academic_success IS 'Live academic success & dropout rate computation';

-- Attendance rate per faculty/year
CREATE VIEW v_kpi_attendance AS
SELECT
    s.faculty_id,
    a.academic_year,
    ROUND(100.0 * SUM(CASE WHEN a.status = 'present' THEN 1 ELSE 0 END)
          / NULLIF(COUNT(*), 0), 2)                          AS attendance_rate_pct
FROM fact_attendance a
JOIN dim_student s ON s.student_id = a.student_id
GROUP BY s.faculty_id, a.academic_year;
COMMENT ON VIEW v_kpi_attendance IS 'Live attendance rate per faculty/year';

-- Budget execution rate per faculty/year
CREATE VIEW v_kpi_budget_execution AS
SELECT
    faculty_id,
    fiscal_year,
    SUM(allocated_amount)                                     AS total_allocated,
    SUM(consumed_amount)                                      AS total_consumed,
    ROUND(100.0 * SUM(consumed_amount)
          / NULLIF(SUM(allocated_amount), 0), 2)             AS execution_rate_pct
FROM fact_budget
GROUP BY faculty_id, fiscal_year;
COMMENT ON VIEW v_kpi_budget_execution IS 'Live budget execution rate';

-- Cost per student per faculty/year
CREATE VIEW v_kpi_cost_per_student AS
WITH expenditure AS (
    SELECT
        faculty_id,
        fiscal_year,
        SUM(amount) AS total_expenditure
    FROM fact_expenditure
    GROUP BY faculty_id, fiscal_year
), enrollment AS (
    SELECT
        s.faculty_id,
        SUBSTRING(e.academic_year FROM 1 FOR 4)::INT AS fiscal_year,
        COUNT(DISTINCT e.student_id) AS enrolled_students
    FROM fact_enrollment e
    JOIN dim_student s ON s.student_id = e.student_id
    WHERE e.academic_year ~ '^[0-9]{4}-[0-9]{4}$'
    GROUP BY s.faculty_id, SUBSTRING(e.academic_year FROM 1 FOR 4)::INT
)
SELECT
    ex.faculty_id,
    ex.fiscal_year,
    ex.total_expenditure,
    COALESCE(en.enrolled_students, 0)                         AS enrolled_students,
    ROUND(ex.total_expenditure / NULLIF(COALESCE(en.enrolled_students, 0), 0), 2) AS cost_per_student
FROM expenditure ex
LEFT JOIN enrollment en
    ON en.faculty_id = ex.faculty_id
   AND en.fiscal_year = ex.fiscal_year;
COMMENT ON VIEW v_kpi_cost_per_student IS 'Live cost per student computation';

-- HR absenteeism rate per faculty/year
CREATE VIEW v_kpi_absenteeism AS
SELECT
    s.faculty_id,
    DATE_TRUNC('year', a.month)::DATE                        AS year,
    ROUND(AVG(a.absenteeism_rate), 2)                        AS avg_absenteeism_rate_pct
FROM fact_attendance_hr a
JOIN dim_staff s ON s.staff_id = a.staff_id
GROUP BY s.faculty_id, DATE_TRUNC('year', a.month)::DATE;
COMMENT ON VIEW v_kpi_absenteeism IS 'Live staff absenteeism rate';

-- Research output per faculty/year
CREATE VIEW v_kpi_research_output AS
SELECT
    p.faculty_id,
    p.publication_year                                        AS year,
    COUNT(*)                                                  AS total_publications,
    COUNT(CASE WHEN p.is_international THEN 1 END)           AS intl_publications,
    COALESCE(SUM(rp.funding_amount), 0)                      AS total_funding_secured,
    COUNT(DISTINCT rp.project_id)
        FILTER (WHERE rp.status = 'active')                  AS active_projects
FROM fact_publication p
LEFT JOIN fact_research_project rp ON rp.faculty_id = p.faculty_id
    AND EXTRACT(YEAR FROM rp.start_date)::INT = p.publication_year
GROUP BY p.faculty_id, p.publication_year;
COMMENT ON VIEW v_kpi_research_output IS 'Live research output KPIs';

-- Student mobility per faculty/year
CREATE VIEW v_kpi_mobility AS
SELECT
    s.faculty_id,
    m.academic_year,
    COUNT(CASE WHEN m.direction = 'outgoing' THEN 1 END)     AS students_outgoing,
    COUNT(CASE WHEN m.direction = 'incoming' THEN 1 END)     AS students_incoming
FROM fact_student_mobility m
JOIN dim_student s ON s.student_id = m.student_id
GROUP BY s.faculty_id, m.academic_year;
COMMENT ON VIEW v_kpi_mobility IS 'Live student mobility KPIs';

-- =============================================================================
-- END OF SCHEMA
-- Tables  : 42
-- Views   : 7 (live KPI helpers)
-- Domains : Academic · Employment · Finance · ESG · HR
--           Research · Infrastructure · Partnerships
-- =============================================================================
