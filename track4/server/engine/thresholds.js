// ── Smart Threshold Definitions ─────────────────────────────
// Each threshold has: warn, critical levels, direction, and a human-readable message template

export const THRESHOLDS = {
  academic: {
    success_rate: {
      warn: 70, critical: 60, direction: 'below',
      metric: 'Success Rate',
      warnMsg: (v, f) => `${f}: Success rate dropped to ${v}% — below the 70% warning threshold. Review exam difficulty and student support programs.`,
      critMsg: (v, f) => `${f}: CRITICAL — Success rate at ${v}%, well below 60%. Immediate academic intervention needed. Consider tutoring programs and curriculum review.`,
    },
    dropout_rate: {
      warn: 10, critical: 15, direction: 'above',
      metric: 'Dropout Rate',
      warnMsg: (v, f) => `${f}: Dropout rate rising to ${v}%. Investigate student satisfaction and financial support availability.`,
      critMsg: (v, f) => `${f}: CRITICAL — ${v}% dropout rate. Systemic issue — launch student retention task force immediately.`,
    },
    attendance_rate: {
      warn: 75, critical: 65, direction: 'below',
      metric: 'Attendance Rate',
      warnMsg: (v, f) => `${f}: Attendance at ${v}% — students may be disengaged. Check scheduling conflicts and teaching quality feedback.`,
      critMsg: (v, f) => `${f}: CRITICAL — Only ${v}% attendance. Possible structural issue — review class sizes, timing, and course relevance.`,
    },
    avg_grade: {
      warn: 10, critical: 8, direction: 'below',
      metric: 'Average Grade',
      warnMsg: (v, f) => `${f}: Average grade dropped to ${v}/20. May indicate overly difficult assessments or preparation gaps.`,
      critMsg: (v, f) => `${f}: CRITICAL — Average grade ${v}/20. Widespread academic difficulty — investigate exam design and prerequisite coverage.`,
    },
  },

  finance: {
    execution_rate: {
      warn_low: 70, critical_low: 60, warn_high: 95, critical_high: 105, direction: 'range',
      metric: 'Budget Execution Rate',
      warnMsg: (v, f, dir) => dir === 'low'
        ? `${f}: Budget execution at ${v}% — underutilization. Are procurement processes blocking spending?`
        : `${f}: Budget execution at ${v}% — approaching overspend. Review remaining commitments.`,
      critMsg: (v, f, dir) => dir === 'low'
        ? `${f}: CRITICAL — Only ${v}% budget executed. Risk of budget clawback by Ministry. Accelerate planned spending.`
        : `${f}: CRITICAL — ${v}% budget overspend! Freeze non-essential purchases and audit recent expenditures.`,
    },
    cost_per_student: {
      warn: 8000, critical: 12000, direction: 'above',
      metric: 'Cost Per Student',
      warnMsg: (v, f) => `${f}: Cost per student reached ${v} TND — above efficient threshold. Review administrative overhead.`,
      critMsg: (v, f) => `${f}: CRITICAL — ${v} TND per student is unsustainable. Benchmark against similar faculties and cut waste.`,
    },
  },

  esg: {
    recycling_rate: {
      warn: 30, critical: 20, direction: 'below',
      metric: 'Recycling Rate',
      warnMsg: (v, f) => `${f}: Recycling at ${v}%. Below national university average. Expand recycling bins and awareness campaigns.`,
      critMsg: (v, f) => `${f}: CRITICAL — ${v}% recycling rate. Non-compliant with UCAR sustainability charter. Immediate action required.`,
    },
    green_commute_pct: {
      warn: 35, critical: 20, direction: 'below',
      metric: 'Green Commute %',
      warnMsg: (v, f) => `${f}: Only ${v}% green commuting. Consider shuttle bus expansion or cycling infrastructure.`,
      critMsg: (v, f) => `${f}: CRITICAL — ${v}% green commute. Campus carbon footprint heavily impacted by car dependency.`,
    },
  },

  hr: {
    absenteeism_rate: {
      warn: 5, critical: 8, direction: 'above',
      metric: 'Staff Absenteeism',
      warnMsg: (v, f) => `${f}: Staff absenteeism at ${v}%. Monitor for burnout patterns and review workload distribution.`,
      critMsg: (v, f) => `${f}: CRITICAL — ${v}% absenteeism. Severe HR issue — conduct staff wellness survey and review policies.`,
    },
    avg_training_hrs: {
      warn: 15, critical: 8, direction: 'below',
      metric: 'Training Hours',
      warnMsg: (v, f) => `${f}: Average training at ${v} hrs/year — below recommended 20hrs. Staff development may stagnate.`,
      critMsg: (v, f) => `${f}: CRITICAL — Only ${v} hrs training. Faculty risks falling behind in pedagogy and research methods.`,
    },
  },

  research: {
    publication_count: {
      warn: 3, critical: 1, direction: 'below',
      metric: 'Publications',
      warnMsg: (v, f) => `${f}: Only ${v} publications this year. Research output declining — check funding and researcher workload.`,
      critMsg: (v, f) => `${f}: CRITICAL — ${v} publication(s). Research output critically low — may impact accreditation and rankings.`,
    },
    active_projects: {
      warn: 2, critical: 0, direction: 'below_or_equal',
      metric: 'Active Research Projects',
      warnMsg: (v, f) => `${f}: Only ${v} active research projects. Pipeline may be drying up — seek new grants.`,
      critMsg: (v, f) => `${f}: CRITICAL — No active research projects! Faculty research mission at risk.`,
    },
  },

  partnerships: {
    active_agreements: {
      warn: 2, critical: 0, direction: 'below_or_equal',
      metric: 'Active Agreements',
      warnMsg: (v, f) => `${f}: Only ${v} active partnership agreements. Expand industry and international connections.`,
      critMsg: (v, f) => `${f}: CRITICAL — No active agreements. Faculty is isolated — student mobility and funding at risk.`,
    },
  },
}
