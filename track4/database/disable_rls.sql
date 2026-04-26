-- =============================================
-- DISABLE RLS on all 45 tables (for dev/demo)
-- Run this in Supabase SQL Editor
-- =============================================

DO $$
DECLARE
    tbl TEXT;
BEGIN
    FOR tbl IN
        SELECT tablename FROM pg_tables
        WHERE schemaname = 'public'
        AND tablename IN (
            'dim_faculty','dim_academic_year','dim_department','dim_program',
            'dim_course','dim_student','dim_staff','dim_researcher',
            'dim_graduate','dim_employer_partner','dim_budget_category',
            'dim_facility','dim_room','dim_partner_institution',
            'fact_attendance','fact_grades','fact_enrollment',
            'fact_employment_outcome','fact_budget','fact_expenditure',
            'fact_energy','fact_waste','fact_mobility','fact_attendance_hr',
            'fact_training','fact_teaching_load','fact_publication',
            'fact_research_project','fact_patent',
            'fact_academic_partnership_research','fact_room_usage',
            'fact_it_equipment','fact_maintenance_work','fact_agreement',
            'fact_student_mobility','fact_intl_project','fact_academic_network',
            'kpi_academic_summary','kpi_employment_summary',
            'kpi_finance_summary','kpi_esg_summary','kpi_hr_summary',
            'kpi_research_summary','kpi_infra_summary','kpi_partnership_summary'
        )
    LOOP
        EXECUTE format('ALTER TABLE public.%I DISABLE ROW LEVEL SECURITY', tbl);
        RAISE NOTICE 'Disabled RLS on: %', tbl;
    END LOOP;
END $$;
