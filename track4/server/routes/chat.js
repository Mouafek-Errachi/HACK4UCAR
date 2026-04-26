import { Router } from 'express'
import { supabase } from '../lib/supabase.js'
import { GoogleGenerativeAI } from '@google/generative-ai'
import dotenv from 'dotenv'
dotenv.config()

const router = Router()
const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY)
const model = genAI.getGenerativeModel({ model: 'gemini-2.0-flash' })

function shortName(n) { return n?.split(' - ')[0] || n }

// ── Load all context data once ──
async function loadContext() {
  const [
    { data: faculties },
    { data: academic },
    { data: finance },
    { data: esg },
    { data: hr },
    { data: research },
    { data: partnerships },
    { data: agreements },
    { data: projects },
    { data: publications },
    { data: students },
    { data: programs },
  ] = await Promise.all([
    supabase.from('dim_faculty').select('*'),
    supabase.from('kpi_academic_summary').select('*, dim_faculty(faculty_name)').order('academic_year', { ascending: false }),
    supabase.from('kpi_finance_summary').select('*, dim_faculty(faculty_name)').order('fiscal_year', { ascending: false }),
    supabase.from('kpi_esg_summary').select('*, dim_faculty(faculty_name)').order('year', { ascending: false }),
    supabase.from('kpi_hr_summary').select('*, dim_faculty(faculty_name)').order('academic_year', { ascending: false }),
    supabase.from('kpi_research_summary').select('*, dim_faculty(faculty_name)').order('year', { ascending: false }),
    supabase.from('kpi_partnership_summary').select('*, dim_faculty(faculty_name)').order('academic_year', { ascending: false }),
    supabase.from('fact_agreement').select('*, dim_faculty(faculty_name), dim_partner_institution(institution_name, country)'),
    supabase.from('fact_research_project').select('*, dim_faculty(faculty_name)'),
    supabase.from('fact_publication').select('title, pub_type, publication_year, journal_or_venue, citation_count, is_international, faculty_id, dim_faculty(faculty_name)'),
    supabase.from('dim_student').select('faculty_id, gender, enrollment_year').limit(500),
    supabase.from('dim_program').select('program_name, degree_level, faculty_id, dim_faculty(faculty_name)'),
  ])

  return { faculties, academic, finance, esg, hr, research, partnerships, agreements, projects, publications, students, programs }
}

// ── Build a structured context summary for the AI ──
function buildContextSummary(ctx) {
  const lines = []
  lines.push('=== UNIVERSITÉ DE CARTHAGE (UCAR) — DATA CONTEXT ===')
  lines.push(`Faculties: ${ctx.faculties?.length || 0}`)

  ctx.faculties?.forEach(f => {
    const name = shortName(f.faculty_name)
    lines.push(`\n--- ${f.faculty_name} ---`)
    lines.push(`City: ${f.city}, Established: ${f.established_year}, Dean: ${f.dean_name}`)

    const acad = ctx.academic?.filter(a => a.faculty_id === f.faculty_id) || []
    if (acad.length) {
      const latest = acad[0]
      lines.push(`Academic (${latest.academic_year}): ${latest.total_students} students, Success: ${latest.success_rate ?? 'N/A'}%, Attendance: ${latest.attendance_rate}%, Dropout: ${latest.dropout_rate ?? 'N/A'}%, Avg Grade: ${latest.avg_grade ?? 'N/A'}/20`)
    }

    const fin = ctx.finance?.filter(a => a.faculty_id === f.faculty_id) || []
    if (fin.length) {
      const latest = fin[0]
      lines.push(`Finance (${latest.fiscal_year}): Budget ${(latest.total_allocated / 1e6).toFixed(2)}M TND, Consumed: ${(latest.total_consumed / 1e6).toFixed(2)}M TND, Execution: ${latest.execution_rate}%, Cost/Student: ${latest.cost_per_student} TND`)
    }

    const esgD = ctx.esg?.filter(a => a.faculty_id === f.faculty_id) || []
    if (esgD.length) {
      const latest = esgD[0]
      lines.push(`ESG (${latest.year}): CO2: ${latest.total_co2_kg}kg, Energy: ${latest.total_energy_kwh}kWh, Recycling: ${latest.recycling_rate}%, Green Commute: ${latest.green_commute_pct}%`)
    }

    const hrD = ctx.hr?.filter(a => a.faculty_id === f.faculty_id) || []
    if (hrD.length) {
      const latest = hrD[0]
      lines.push(`HR (${latest.academic_year}): Headcount: ${latest.total_headcount} (${latest.teaching_headcount} teaching, ${latest.admin_headcount} admin), Absenteeism: ${latest.absenteeism_rate}%, Avg Training: ${latest.avg_training_hrs}hrs`)
    }

    const resD = ctx.research?.filter(a => a.faculty_id === f.faculty_id) || []
    if (resD.length) {
      const latest = resD[0]
      lines.push(`Research (${latest.year}): ${latest.publication_count} publications (${latest.intl_pub_count} international), ${latest.active_projects} projects, Funding: ${(latest.total_funding / 1e6).toFixed(2)}M TND, Patents: ${latest.patent_count}`)
    }

    const partD = ctx.partnerships?.filter(a => a.faculty_id === f.faculty_id) || []
    if (partD.length) {
      const latest = partD[0]
      lines.push(`Partnerships (${latest.academic_year}): ${latest.active_agreements} agreements, ${latest.students_outgoing} outgoing, ${latest.students_incoming} incoming, ${latest.intl_projects} intl projects`)
    }

    const ags = ctx.agreements?.filter(a => a.faculty_id === f.faculty_id) || []
    if (ags.length) {
      lines.push(`Agreements:`)
      ags.forEach(ag => {
        const partner = ag.dim_partner_institution?.institution_name || 'Unknown'
        const country = ag.dim_partner_institution?.country || ''
        lines.push(`  - ${ag.agreement_type?.toUpperCase()} with ${partner} (${country}): ${ag.start_date} to ${ag.end_date}, Status: ${ag.status}, Domains: ${ag.domains_covered}, Signed by: ${ag.signed_by}`)
      })
    }

    const projs = ctx.projects?.filter(p => p.faculty_id === f.faculty_id) || []
    if (projs.length) {
      lines.push(`Research Projects:`)
      projs.forEach(p => {
        lines.push(`  - "${p.title}": ${p.status}, ${p.start_date} to ${p.end_date}, Funding: ${(p.funding_amount/1000).toFixed(0)}K TND from ${p.funding_source} (${p.funding_type})`)
      })
    }

    const pubs = ctx.publications?.filter(p => p.faculty_id === f.faculty_id) || []
    if (pubs.length) {
      lines.push(`Publications:`)
      pubs.forEach(p => {
        lines.push(`  - "${p.title}" (${p.publication_year}) in ${p.journal_or_venue}, ${p.citation_count} citations, ${p.is_international ? 'International' : 'National'}`)
      })
    }

    const progs = ctx.programs?.filter(p => p.faculty_id === f.faculty_id) || []
    if (progs.length) {
      lines.push(`Programs: ${progs.map(p => `${p.program_name} (${p.degree_level})`).join(', ')}`)
    }
  })

  return lines.join('\n')
}

// ── Data-driven answer when Gemini is down ──
function answerWithoutAI(message, ctx) {
  const msg = message.toLowerCase()

  // Faculty-specific questions
  for (const f of (ctx.faculties || [])) {
    const name = shortName(f.faculty_name).toLowerCase()
    if (msg.includes(name.toLowerCase())) {
      const acad = ctx.academic?.find(a => a.faculty_id === f.faculty_id)
      const fin = ctx.finance?.find(a => a.faculty_id === f.faculty_id)
      const res = ctx.research?.find(a => a.faculty_id === f.faculty_id)
      const part = ctx.partnerships?.find(a => a.faculty_id === f.faculty_id)
      const ags = ctx.agreements?.filter(a => a.faculty_id === f.faculty_id) || []
      const projs = ctx.projects?.filter(p => p.faculty_id === f.faculty_id) || []
      const progs = ctx.programs?.filter(p => p.faculty_id === f.faculty_id) || []

      let answer = `**${f.faculty_name}**\n📍 ${f.city} · Est. ${f.established_year}\n👤 Dean: ${f.dean_name}\n\n`

      if (acad) answer += `📚 **Academic** (${acad.academic_year}): ${acad.total_students} students, ${acad.success_rate ?? 'N/A'}% success rate, ${acad.attendance_rate}% attendance, ${acad.dropout_rate ?? 'N/A'}% dropout\n\n`
      if (fin) answer += `💰 **Finance** (${fin.fiscal_year}): ${(fin.total_allocated / 1e6).toFixed(2)}M TND budget, ${fin.execution_rate}% execution, ${fin.cost_per_student} TND/student\n\n`
      if (res) answer += `🔬 **Research** (${res.year}): ${res.publication_count} publications, ${res.active_projects} active projects, ${(res.total_funding / 1e6).toFixed(2)}M TND funding\n\n`
      if (part) answer += `🤝 **Partnerships** (${part.academic_year}): ${part.active_agreements} agreements, ${part.students_outgoing} outgoing / ${part.students_incoming} incoming students\n\n`

      if (ags.length) {
        answer += `📋 **Agreements:**\n`
        ags.forEach(ag => {
          const p = ag.dim_partner_institution?.institution_name || 'Unknown'
          const c = ag.dim_partner_institution?.country || ''
          answer += `• ${ag.agreement_type?.toUpperCase()} with ${p} (${c}) — ${ag.start_date} to ${ag.end_date} [${ag.status}]\n`
        })
        answer += '\n'
      }

      if (projs.length) {
        answer += `🧪 **Research Projects:**\n`
        projs.forEach(p => answer += `• "${p.title}" — ${p.status}, ${(p.funding_amount/1000).toFixed(0)}K TND from ${p.funding_source}\n`)
        answer += '\n'
      }

      if (progs.length) {
        answer += `🎓 **Programs:** ${progs.map(p => `${p.program_name} (${p.degree_level})`).join(', ')}\n`
      }

      return answer
    }
  }

  // General questions
  if (msg.includes('how many facult') || msg.includes('list facult') || msg.includes('all facult') || msg.includes('what facult')) {
    let answer = `UCAR has **${ctx.faculties?.length || 0} faculties** in our database:\n\n`
    ctx.faculties?.forEach(f => {
      answer += `🏛️ **${shortName(f.faculty_name)}** — ${f.city}, Dean: ${f.dean_name}\n`
    })
    return answer
  }

  if (msg.includes('student') && (msg.includes('total') || msg.includes('how many') || msg.includes('number'))) {
    const total = ctx.academic?.filter((r, i, arr) => i === arr.findIndex(a => a.faculty_id === r.faculty_id))
      .reduce((sum, r) => sum + (r.total_students || 0), 0)
    return `UCAR currently has **${total} students** across all tracked faculties.`
  }

  if (msg.includes('budget') || msg.includes('financ')) {
    let answer = '💰 **Financial Overview:**\n\n'
    const seen = new Set()
    ctx.finance?.forEach(f => {
      if (seen.has(f.faculty_id)) return
      seen.add(f.faculty_id)
      answer += `• **${shortName(f.dim_faculty?.faculty_name)}** (${f.fiscal_year}): ${(f.total_allocated / 1e6).toFixed(2)}M TND allocated, ${f.execution_rate}% executed\n`
    })
    return answer
  }

  if (msg.includes('research') || msg.includes('publication') || msg.includes('project')) {
    let answer = '🔬 **Research Overview:**\n\n'
    const seen = new Set()
    ctx.research?.forEach(r => {
      if (seen.has(r.faculty_id)) return
      seen.add(r.faculty_id)
      answer += `• **${shortName(r.dim_faculty?.faculty_name)}** (${r.year}): ${r.publication_count} pubs, ${r.active_projects} projects, ${(r.total_funding / 1e6).toFixed(2)}M TND\n`
    })
    if (ctx.projects?.length) {
      answer += '\n**Active Projects:**\n'
      ctx.projects.forEach(p => answer += `• "${p.title}" at ${shortName(p.dim_faculty?.faculty_name)} — ${p.status}, ${(p.funding_amount/1000).toFixed(0)}K TND from ${p.funding_source}\n`)
    }
    return answer
  }

  if (msg.includes('partner') || msg.includes('agreement') || msg.includes('mobility')) {
    let answer = '🤝 **Partnerships Overview:**\n\n'
    ctx.agreements?.forEach(ag => {
      const p = ag.dim_partner_institution?.institution_name || 'Unknown'
      const c = ag.dim_partner_institution?.country || ''
      answer += `• **${shortName(ag.dim_faculty?.faculty_name)}** ↔ ${p} (${c}): ${ag.agreement_type?.toUpperCase()}, ${ag.start_date} → ${ag.end_date} [${ag.status}]\n`
    })
    return answer
  }

  if (msg.includes('esg') || msg.includes('sustainability') || msg.includes('carbon') || msg.includes('energy')) {
    let answer = '🌱 **ESG/Sustainability Overview:**\n\n'
    const seen = new Set()
    ctx.esg?.forEach(e => {
      if (seen.has(e.faculty_id)) return
      seen.add(e.faculty_id)
      answer += `• **${shortName(e.dim_faculty?.faculty_name)}** (${e.year}): CO₂: ${e.total_co2_kg}kg, Recycling: ${e.recycling_rate}%, Green Commute: ${e.green_commute_pct}%\n`
    })
    return answer
  }

  if (msg.includes('hr') || msg.includes('staff') || msg.includes('headcount') || msg.includes('training')) {
    let answer = '👥 **HR Overview:**\n\n'
    const seen = new Set()
    ctx.hr?.forEach(h => {
      if (seen.has(h.faculty_id)) return
      seen.add(h.faculty_id)
      answer += `• **${shortName(h.dim_faculty?.faculty_name)}** (${h.academic_year}): ${h.total_headcount} staff (${h.teaching_headcount} teaching), Absenteeism: ${h.absenteeism_rate}%, Training: ${h.avg_training_hrs}hrs\n`
    })
    return answer
  }

  if (msg.includes('hello') || msg.includes('hi') || msg.includes('hey') || msg.includes('bonjour') || msg.includes('salut')) {
    return `Hello! 👋 I'm the **UCAR Nexus Assistant**. I can help you explore data about the University of Carthage's faculties.\n\nTry asking me about:\n• A specific faculty (e.g. "Tell me about ENSTAB")\n• Students, budgets, research, partnerships\n• ESG & sustainability metrics\n• Staff & HR data\n\nWhat would you like to know?`
  }

  return `I can help you with information about UCAR's faculties. Try asking about:\n\n• **"Tell me about ENSTAB"** — Faculty profile\n• **"How many students?"** — Enrollment data\n• **"Show me the budget"** — Financial overview\n• **"Research projects"** — Publications & grants\n• **"Partnerships"** — Agreements & mobility\n• **"ESG data"** — Sustainability metrics\n• **"HR overview"** — Staff & training data`
}

// ── Chat endpoint ──
router.post('/', async (req, res) => {
  try {
    const { message, history = [] } = req.body
    if (!message) return res.status(400).json({ error: 'Message required' })

    const ctx = await loadContext()
    const contextSummary = buildContextSummary(ctx)

    // Try Gemini first
    try {
      const chatHistory = history.slice(-6).map(h => ({
        role: h.role === 'user' ? 'user' : 'model',
        parts: [{ text: h.content }],
      }))

      const chat = model.startChat({
        history: [
          { role: 'user', parts: [{ text: `You are the UCAR Nexus Assistant, a helpful chatbot for the Université de Carthage chancellor dashboard. You answer questions about faculty data, KPIs, students, budgets, research, partnerships, and sustainability. Be concise, use markdown formatting, and cite specific numbers. Here is all the data you have access to:\n\n${contextSummary}\n\nAlways answer in the same language the user writes in (French or English). If the data doesn't contain the answer, say so honestly.` }] },
          { role: 'model', parts: [{ text: 'Understood! I am the UCAR Nexus Assistant. I have full access to the university data. I will provide concise, data-driven answers with specific numbers. How can I help?' }] },
          ...chatHistory,
        ],
      })

      const result = await chat.sendMessage(message)
      const text = result.response.text()

      return res.json({ reply: text, engine: 'gemini' })
    } catch (aiErr) {
      console.warn('Chat Gemini fallback:', aiErr.message?.substring(0, 60))
      const reply = answerWithoutAI(message, ctx)
      return res.json({ reply, engine: 'data-driven' })
    }
  } catch (err) {
    console.error('Chat error:', err)
    res.status(500).json({ error: err.message })
  }
})

export default router
