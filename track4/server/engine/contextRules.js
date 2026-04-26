// ── Context-Aware Rules ─────────────────────────────────────
// Filters out alerts that represent NORMAL seasonal/calendar patterns
// so deans don't get overwhelmed with noise.

const MONTH = new Date().getMonth() + 1 // 1-12

const RULES = [
  {
    id: 'summer_enrollment',
    description: 'No enrollment alerts during summer (Jun-Aug)',
    applies: (domain, metric) => domain === 'academic' && metric === 'total_students',
    suppress: () => MONTH >= 6 && MONTH <= 8,
    reason: 'Summer break — enrollment normally paused between June and August.',
  },
  {
    id: 'year_end_budget_spike',
    description: 'Budget execution >95% is normal in Nov-Dec (fiscal year end)',
    applies: (domain, metric) => domain === 'finance' && metric === 'execution_rate',
    suppress: (value) => MONTH >= 11 && value >= 90 && value <= 105,
    reason: 'Normal fiscal year-end spending acceleration — departments executing remaining budget.',
  },
  {
    id: 'exam_period_attendance',
    description: 'Attendance drops during exam periods (Jan, Jun) are normal',
    applies: (domain, metric) => domain === 'academic' && metric === 'attendance_rate',
    suppress: (value) => (MONTH === 1 || MONTH === 6) && value >= 55,
    reason: 'Exam period — students attend fewer regular classes while preparing for exams.',
  },
  {
    id: 'winter_energy_spike',
    description: 'Higher energy consumption in winter months (Dec-Feb) is expected',
    applies: (domain, metric) => domain === 'esg' && metric === 'total_energy_kwh',
    suppress: () => MONTH >= 12 || MONTH <= 2,
    reason: 'Winter heating — elevated energy consumption is normal in December through February.',
  },
  {
    id: 'summer_research_dip',
    description: 'Fewer publications in summer is normal (conference/review cycles)',
    applies: (domain, metric) => domain === 'research' && metric === 'publication_count',
    suppress: () => MONTH >= 7 && MONTH <= 9,
    reason: 'Summer conference cycle — publications typically submitted in spring, published in fall.',
  },
  {
    id: 'ramadan_attendance',
    description: 'Slight attendance dips during Ramadan are expected in Tunisian context',
    applies: (domain, metric) => domain === 'hr' && metric === 'absenteeism_rate',
    suppress: (value) => value <= 7, // only suppress if mild
    reason: 'Seasonal pattern — minor absenteeism fluctuation during religious observances.',
  },
]

/**
 * Check if an alert should be suppressed based on context rules.
 * @param {string} domain - 'academic', 'finance', etc.
 * @param {string} metric - the specific KPI metric name
 * @param {number} value - the current metric value
 * @returns {{ suppressed: boolean, reason?: string }}
 */
export function shouldSuppressAlert(domain, metric, value) {
  for (const rule of RULES) {
    if (rule.applies(domain, metric) && rule.suppress(value)) {
      return { suppressed: true, reason: rule.reason, ruleId: rule.id }
    }
  }
  return { suppressed: false }
}

export { RULES }
