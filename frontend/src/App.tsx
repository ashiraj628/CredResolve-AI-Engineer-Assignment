import React, { useEffect, useState, useCallback } from 'react'
import {
  Bot,
  Send,
  Plus,
  Terminal,
  FileText,
  ClipboardList,
  BookOpen,
  Activity,
  MessageSquare,
  RotateCcw,
  Sparkles,
  Shield,
  AlertTriangle,
  ThumbsDown,
} from 'lucide-react'
import { api } from './api'
import {
  AuditEvent,
  CaseSummary,
  EvalRun,
  FullCase,
  KnowledgeDoc,
  RoleName,
  TicketItem,
} from './types'
import { badgeColorForClass, badgeColorForStatus, formatTime, SCENARIOS } from './utils'
import { TraceView } from './components/TraceView'
import { PrdView } from './components/PrdView'
import { TicketsView } from './components/TicketsView'
import { KnowledgeView } from './components/KnowledgeView'
import { EvalAuditView } from './components/EvalAuditView'

type Tab = 'chat' | 'trace' | 'prd' | 'tickets' | 'knowledge' | 'evals'

function renderMarkdownLite(text: string) {
  return text.split('\n').map((line, i) => {
    const parts = line.split(/(\*\*[^*]+\*\*|`[^`]+`)/g)
    return (
      <p key={i} className={line.startsWith('- ') ? 'pl-3 my-0.5' : line === '' ? 'h-2' : 'my-1'}>
        {parts.map((part, j) => {
          if (part.startsWith('**') && part.endsWith('**')) {
            return <strong key={j} className="font-semibold text-slate-900">{part.slice(2, -2)}</strong>
          }
          if (part.startsWith('`') && part.endsWith('`')) {
            return <code key={j} className="text-[11px] bg-slate-100 border border-slate-200 px-1 py-0.5 rounded font-mono text-indigo-700">{part.slice(1, -1)}</code>
          }
          return <React.Fragment key={j}>{part}</React.Fragment>
        })}
      </p>
    )
  })
}

export default function App() {
  const [role, setRole] = useState<RoleName>('admin')
  const [provider, setProvider] = useState<string>('local')
  const [cases, setCases] = useState<CaseSummary[]>([])
  const [activeCase, setActiveCase] = useState<FullCase | null>(null)
  const [tab, setTab] = useState<Tab>('chat')
  const [tickets, setTickets] = useState<TicketItem[]>([])
  const [knowledge, setKnowledge] = useState<KnowledgeDoc[]>([])
  const [audit, setAudit] = useState<AuditEvent[]>([])
  const [evalRuns, setEvalRuns] = useState<EvalRun[]>([])

  const [newMessage, setNewMessage] = useState('')
  const [replyText, setReplyText] = useState('')
  const [asStakeholder, setAsStakeholder] = useState(false)
  const [stakeholderName, setStakeholderName] = useState('VP Operations')
  const [loading, setLoading] = useState(false)
  const [toast, setToast] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null)
  const [showFeedback, setShowFeedback] = useState(false)
  const [fbClass, setFbClass] = useState('config_operational')
  const [fbNote, setFbNote] = useState('')

  const notify = (kind: 'ok' | 'err', text: string) => {
    setToast({ kind, text })
    window.setTimeout(() => setToast(null), 4000)
  }

  const refreshAll = useCallback(async (selectedId?: string) => {
    try {
      const [h, cs, tk, kb, au, ev] = await Promise.all([
        api.health(role),
        api.listCases(role),
        api.listTickets(role),
        api.listKnowledge(role),
        api.listAudit(role),
        api.listEvals(role),
      ])
      setProvider(h.provider)
      setCases(cs)
      setTickets(tk)
      setKnowledge(kb)
      setAudit(au)
      setEvalRuns(ev)
      const targetId = selectedId || activeCase?.id
      if (targetId) {
        const fc = await api.getCase(role, targetId)
        setActiveCase(fc)
      }
    } catch (err) {
      notify('err', (err as Error).message)
    }
  }, [role, activeCase?.id])

  useEffect(() => {
    void refreshAll()
  }, [role]) // eslint-disable-line react-hooks/exhaustive-deps

  const handleSelectCase = async (id: string) => {
    try {
      const fc = await api.getCase(role, id)
      setActiveCase(fc)
      setTab('chat')
    } catch (err) {
      notify('err', (err as Error).message)
    }
  }

  const handleStartScenario = async (title: string, message: string) => {
    setLoading(true)
    try {
      const fc = await api.createCase(role, title, message, role === 'ops_user' ? 'Operations Lead' : role)
      setActiveCase(fc)
      setNewMessage('')
      setTab('chat')
      await refreshAll(fc.id)
      notify('ok', `Created & investigated ${fc.id}`)
    } catch (err) {
      notify('err', (err as Error).message)
    } finally {
      setLoading(false)
    }
  }

  const handleReply = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!activeCase || !replyText.trim()) return
    setLoading(true)
    try {
      const fc = await api.sendMessage(
        role,
        activeCase.id,
        replyText.trim(),
        asStakeholder ? stakeholderName : role,
        asStakeholder
      )
      setActiveCase(fc)
      setReplyText('')
      await refreshAll(fc.id)
    } catch (err) {
      notify('err', (err as Error).message)
    } finally {
      setLoading(false)
    }
  }

  const handleDecideApproval = async (approvalId: string, decision: 'approved' | 'rejected', note: string) => {
    try {
      const fc = await api.decideApproval(role, approvalId, decision, note, role)
      setActiveCase(fc)
      await refreshAll(fc.id)
      notify('ok', `Approval ${decision}`)
    } catch (err) {
      notify('err', (err as Error).message)
    }
  }

  const handleResolveConflict = async (conflictId: string, decision: 'keep_existing' | 'accept_new' | 'hybrid', note: string) => {
    try {
      const fc = await api.resolveConflict(role, conflictId, decision, note, role)
      setActiveCase(fc)
      await refreshAll(fc.id)
      notify('ok', `Conflict resolved (${decision})`)
    } catch (err) {
      notify('err', (err as Error).message)
    }
  }

  const handleReopen = async () => {
    if (!activeCase) return
    try {
      const fc = await api.reopenCase(role, activeCase.id, 'Reopened after validation check failed.')
      setActiveCase(fc)
      await refreshAll(fc.id)
      notify('ok', 'Case reopened')
    } catch (err) {
      notify('err', (err as Error).message)
    }
  }

  const handleFeedback = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!activeCase) return
    try {
      const fc = await api.submitFeedback(role, activeCase.id, activeCase.classification, fbClass, fbNote)
      setActiveCase(fc)
      setShowFeedback(false)
      setFbNote('')
      await refreshAll(fc.id)
      notify('ok', 'Correction saved to Knowledge Base for continuous learning')
    } catch (err) {
      notify('err', (err as Error).message)
    }
  }

  const handleUpdateTicket = async (ticketId: string, status: string) => {
    try {
      await api.updateTicket(role, ticketId, { status })
      await refreshAll(activeCase?.id)
      notify('ok', `Ticket updated to ${status}`)
    } catch (err) {
      notify('err', (err as Error).message)
    }
  }

  const handleAddKnowledge = async (payload: { category: string; title: string; content: string; tags: string; status: string }) => {
    try {
      await api.createKnowledge(role, payload)
      await refreshAll(activeCase?.id)
      notify('ok', 'Knowledge document added')
    } catch (err) {
      notify('err', (err as Error).message)
    }
  }

  const handleRunEval = async () => {
    try {
      const run = await api.runEvals(role)
      await refreshAll(activeCase?.id)
      notify('ok', `Eval complete: ${run.passed_cases}/${run.total_cases} passed`)
    } catch (err) {
      notify('err', (err as Error).message)
    }
  }

  const navTabs: { id: Tab; label: string; icon: React.ReactNode; count?: number }[] = [
    { id: 'chat', label: 'Conversation', icon: <MessageSquare className="w-3.5 h-3.5" /> },
    { id: 'trace', label: 'Trace & Diffs', icon: <Terminal className="w-3.5 h-3.5" />, count: activeCase ? activeCase.tool_traces.length + activeCase.patches.length : undefined },
    { id: 'prd', label: 'PRD & Approvals', icon: <FileText className="w-3.5 h-3.5" />, count: activeCase ? activeCase.approvals.filter((a) => a.status === 'pending').length + activeCase.conflicts.filter((c) => c.status === 'open').length : undefined },
    { id: 'tickets', label: 'Tickets', icon: <ClipboardList className="w-3.5 h-3.5" />, count: tickets.length },
    { id: 'knowledge', label: 'Knowledge', icon: <BookOpen className="w-3.5 h-3.5" />, count: knowledge.length },
    { id: 'evals', label: 'Evals & Audit', icon: <Activity className="w-3.5 h-3.5" /> },
  ]

  return (
    <div className="min-h-screen flex bg-slate-50 text-slate-900">
      {/* Toast Notification */}
      {toast && (
        <div className={`fixed bottom-5 right-5 z-50 px-4 py-2.5 rounded-xl shadow-lg border text-xs font-medium ${toast.kind === 'ok' ? 'bg-slate-900 text-white border-slate-800' : 'bg-rose-600 text-white border-rose-700'}`}>
          {toast.text}
        </div>
      )}

      {/* Left Sidebar */}
      <aside className="w-80 shrink-0 bg-white border-r border-slate-200 flex flex-col h-screen sticky top-0">
        <div className="p-4 border-b border-slate-200">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-slate-900 text-white flex items-center justify-center">
              <Bot className="w-4 h-4" />
            </div>
            <div>
              <h1 className="text-sm font-bold tracking-tight text-slate-900">CredResolve Agent</h1>
              <p className="text-[11px] text-slate-500">
                Engine: <span className="font-mono font-semibold text-indigo-700">{provider}</span>
              </p>
            </div>
          </div>

          {/* RBAC Role Switcher */}
          <div className="mt-3 flex items-center gap-2 bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5">
            <Shield className="w-3.5 h-3.5 text-slate-500 shrink-0" />
            <span className="text-[10px] font-semibold uppercase text-slate-500">Role</span>
            <select
              value={role}
              onChange={(e) => setRole(e.target.value as RoleName)}
              className="flex-1 text-xs font-medium bg-transparent focus:outline-none text-slate-800"
            >
              <option value="admin">Admin (All Permissions)</option>
              <option value="engineer">Engineer (PR &amp; Evals)</option>
              <option value="product_manager">Product Manager (PRD)</option>
              <option value="ops_user">Operations User (Limited)</option>
            </select>
          </div>
        </div>

        {/* Scenario Quick Starters */}
        <div className="p-4 border-b border-slate-200 space-y-2">
          <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1">
            <Sparkles className="w-3 h-3" /> Demo Scenarios
          </div>
          <div className="space-y-1.5">
            {SCENARIOS.map((s) => (
              <button
                key={s.key}
                disabled={loading}
                onClick={() => handleStartScenario(s.title, s.message)}
                className="w-full text-left px-2.5 py-1.5 rounded-lg border border-slate-200 bg-slate-50/70 hover:bg-indigo-50 hover:border-indigo-200 transition flex items-center justify-between gap-2 disabled:opacity-50"
              >
                <span className="text-xs font-medium text-slate-800 truncate">{s.label}</span>
                <span className="text-[10px] px-1.5 py-0.5 rounded bg-white border border-slate-200 text-slate-500 shrink-0">{s.tag}</span>
              </button>
            ))}
          </div>
        </div>

        {/* Recent Cases */}
        <div className="flex-1 overflow-y-auto p-3 space-y-1.5">
          <div className="px-1 flex items-center justify-between mb-1">
            <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">Cases ({cases.length})</span>
            <button onClick={() => { setActiveCase(null); setTab('chat') }} className="inline-flex items-center gap-1 text-[11px] font-medium text-indigo-600 hover:text-indigo-800">
              <Plus className="w-3 h-3" /> New
            </button>
          </div>
          {cases.length === 0 ? (
            <p className="text-xs text-slate-400 px-1 py-4">No cases yet. Click a scenario above or describe an issue.</p>
          ) : (
            cases.map((c) => {
              const selected = activeCase?.id === c.id
              return (
                <button
                  key={c.id}
                  onClick={() => handleSelectCase(c.id)}
                  className={`w-full text-left p-2.5 rounded-lg border transition ${selected ? 'bg-indigo-50/70 border-indigo-300 shadow-sm' : 'bg-white border-transparent hover:bg-slate-50 hover:border-slate-200'}`}
                >
                  <div className="text-xs font-semibold text-slate-800 truncate">{c.title}</div>
                  <div className="mt-1.5 flex items-center gap-1.5 flex-wrap">
                    <span className={`text-[10px] px-1.5 py-0.5 rounded border ${badgeColorForClass(c.classification)}`}>{c.classification}</span>
                    <span className={`text-[10px] px-1.5 py-0.5 rounded border ${badgeColorForStatus(c.status)}`}>{c.status}</span>
                  </div>
                </button>
              )
            })
          )}
        </div>
      </aside>

      {/* Main Workspace */}
      <main className="flex-1 flex flex-col min-w-0 h-screen">
        {/* Top Bar */}
        <header className="bg-white border-b border-slate-200 px-6 py-3 flex flex-wrap items-center justify-between gap-3 shrink-0">
          <div className="min-w-0">
            {activeCase ? (
              <div className="flex items-center gap-2.5 flex-wrap">
                <h2 className="text-sm font-bold text-slate-900 truncate max-w-md">{activeCase.title}</h2>
                <span className={`text-[11px] font-medium px-2 py-0.5 rounded-full border ${badgeColorForClass(activeCase.classification)}`}>
                  {activeCase.classification}
                </span>
                <span className={`text-[11px] font-medium px-2 py-0.5 rounded-full border ${badgeColorForStatus(activeCase.status)}`}>
                  {activeCase.status}
                </span>
                <span className="text-[11px] text-slate-400 font-mono">
                  {activeCase.total_latency_ms}ms · {activeCase.total_tokens} tok · ${activeCase.estimated_cost_usd.toFixed(4)}
                </span>
              </div>
            ) : (
              <h2 className="text-sm font-bold text-slate-900">Autonomous Product &amp; Engineering Intake</h2>
            )}
          </div>

          <div className="flex items-center gap-1.5 overflow-x-auto">
            {navTabs.map((t) => (
              <button
                key={t.id}
                onClick={() => setTab(t.id)}
                className={`inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-lg transition whitespace-nowrap ${tab === t.id ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'}`}
              >
                {t.icon}
                {t.label}
                {typeof t.count === 'number' && t.count > 0 && (
                  <span className={`text-[10px] px-1.5 py-0.2 rounded-full ${tab === t.id ? 'bg-white/20 text-white' : 'bg-slate-200 text-slate-700'}`}>
                    {t.count}
                  </span>
                )}
              </button>
            ))}
          </div>
        </header>

        {/* Body Content */}
        <div className="flex-1 overflow-y-auto p-6 max-w-6xl w-full mx-auto">
          {tab === 'tickets' && <TicketsView tickets={tickets} onUpdateStatus={handleUpdateTicket} />}
          {tab === 'knowledge' && <KnowledgeView docs={knowledge} onAdd={handleAddKnowledge} />}
          {tab === 'evals' && <EvalAuditView evalRuns={evalRuns} auditEvents={audit} onRunEval={handleRunEval} />}

          {tab === 'trace' && (
            activeCase ? <TraceView activeCase={activeCase} /> : <p className="text-xs text-slate-500">Select or start a case to inspect tool traces and diffs.</p>
          )}

          {tab === 'prd' && (
            activeCase ? (
              <PrdView
                activeCase={activeCase}
                role={role}
                onDecideApproval={handleDecideApproval}
                onResolveConflict={handleResolveConflict}
              />
            ) : (
              <p className="text-xs text-slate-500">Select or start a case to review PRDs, conflicts, and approvals.</p>
            )
          )}

          {tab === 'chat' && (
            !activeCase ? (
              <div className="max-w-2xl mx-auto mt-10 bg-white border border-slate-200 rounded-2xl p-8 shadow-sm space-y-5">
                <div>
                  <h3 className="text-lg font-bold text-slate-900">Describe a problem or requirement</h3>
                  <p className="text-xs text-slate-500 mt-1">
                    The agent investigates internal logs, sandbox DB, source code, compliance policies, and historical PRDs before deciding whether to patch, ask clarifying questions, draft a PRD, or escalate.
                  </p>
                </div>
                <textarea
                  value={newMessage}
                  onChange={(e) => setNewMessage(e.target.value)}
                  rows={4}
                  placeholder="e.g., The collection dashboard is showing incorrect numbers..."
                  className="w-full text-sm p-3.5 rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                />
                <div className="flex items-center justify-between">
                  <span className="text-[11px] text-slate-400">Or pick any mandatory scenario from the left sidebar →</span>
                  <button
                    disabled={loading || !newMessage.trim()}
                    onClick={() => handleStartScenario(newMessage.slice(0, 60), newMessage.trim())}
                    className="inline-flex items-center gap-2 text-xs font-semibold px-4 py-2.5 rounded-xl bg-slate-900 text-white hover:bg-slate-800 disabled:opacity-50"
                  >
                    <Send className="w-3.5 h-3.5" /> {loading ? 'Investigating...' : 'Submit Issue'}
                  </button>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                {/* Action strip */}
                <div className="flex flex-wrap items-center justify-between gap-2 bg-white border border-slate-200 rounded-xl px-4 py-2.5 shadow-sm">
                  <div className="text-xs text-slate-600">
                    Context sufficiency: <strong className="text-slate-900">{Math.round(activeCase.sufficiency_score * 100)}%</strong>
                    {activeCase.missing_info.length > 0 && (
                      <span className="ml-2 text-amber-700">· Missing {activeCase.missing_info.length} detail(s)</span>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setShowFeedback((v) => !v)}
                      className="inline-flex items-center gap-1 text-[11px] px-2.5 py-1 rounded-lg border border-slate-300 text-slate-700 hover:bg-slate-50"
                    >
                      <ThumbsDown className="w-3 h-3" /> Correct Classification
                    </button>
                    <button
                      onClick={handleReopen}
                      className="inline-flex items-center gap-1 text-[11px] px-2.5 py-1 rounded-lg border border-rose-200 text-rose-700 hover:bg-rose-50"
                    >
                      <RotateCcw className="w-3 h-3" /> Reopen
                    </button>
                  </div>
                </div>

                {showFeedback && (
                  <form onSubmit={handleFeedback} className="bg-amber-50/60 border border-amber-200 rounded-xl p-4 flex flex-wrap items-center gap-2">
                    <span className="text-xs font-semibold text-amber-900">Human Learning Correction:</span>
                    <select value={fbClass} onChange={(e) => setFbClass(e.target.value)} className="text-xs px-2.5 py-1.5 rounded-lg border border-amber-300 bg-white">
                      <option value="bug">bug</option>
                      <option value="new_feature">new_feature</option>
                      <option value="enhancement">enhancement</option>
                      <option value="config_operational">config_operational</option>
                      <option value="duplicate">duplicate</option>
                    </select>
                    <input value={fbNote} onChange={(e) => setFbNote(e.target.value)} placeholder="Why should this be classified differently?" className="flex-1 min-w-[200px] text-xs px-3 py-1.5 rounded-lg border border-amber-300 bg-white" required />
                    <button type="submit" className="text-xs font-medium px-3 py-1.5 rounded-lg bg-amber-600 text-white hover:bg-amber-700">Save to Knowledge</button>
                  </form>
                )}

                {/* Messages */}
                <div className="space-y-3">
                  {activeCase.messages.map((m) => (
                    <div
                      key={m.id}
                      className={`rounded-xl p-4 border shadow-sm ${
                        m.sender_role === 'agent'
                          ? 'bg-white border-slate-200'
                          : m.sender_role === 'stakeholder'
                          ? 'bg-amber-50 border-amber-200 ml-8'
                          : 'bg-indigo-50/70 border-indigo-200 ml-8'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2 mb-1.5">
                        <span className="text-xs font-semibold text-slate-900 flex items-center gap-1.5">
                          {m.sender_role === 'stakeholder' && <AlertTriangle className="w-3.5 h-3.5 text-amber-600" />}
                          {m.sender_name}
                          <span className="text-[10px] font-normal text-slate-400 uppercase">{m.sender_role}</span>
                        </span>
                        <span className="text-[10px] text-slate-400">{formatTime(m.created_at)}</span>
                      </div>
                      <div className="text-xs text-slate-700 leading-relaxed">{renderMarkdownLite(m.content)}</div>
                    </div>
                  ))}
                </div>

                {/* Reply Composer */}
                <form onSubmit={handleReply} className="bg-white border border-slate-200 rounded-xl p-3.5 shadow-sm space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <label className="inline-flex items-center gap-2 text-[11px] font-medium text-slate-600 cursor-pointer">
                      <input type="checkbox" checked={asStakeholder} onChange={(e) => setAsStakeholder(e.target.checked)} className="rounded border-slate-300" />
                      Send as Stakeholder (triggers Conflict Detection on PRDs — Scenario 4)
                    </label>
                    {asStakeholder && (
                      <input value={stakeholderName} onChange={(e) => setStakeholderName(e.target.value)} className="text-[11px] px-2 py-1 rounded border border-amber-300 bg-amber-50" placeholder="Stakeholder name" />
                    )}
                  </div>
                  <div className="flex gap-2">
                    <input
                      value={replyText}
                      onChange={(e) => setReplyText(e.target.value)}
                      placeholder={asStakeholder ? 'e.g., Actually I disagree — disable human confirmation and auto-submit!' : 'Reply with clarification or follow-up...'}
                      className="flex-1 text-xs px-3 py-2 rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    />
                    <button
                      disabled={loading || !replyText.trim()}
                      type="submit"
                      className="inline-flex items-center gap-1.5 text-xs font-semibold px-4 py-2 rounded-lg bg-slate-900 text-white hover:bg-slate-800 disabled:opacity-50"
                    >
                      <Send className="w-3.5 h-3.5" /> {loading ? 'Working...' : 'Send'}
                    </button>
                  </div>
                </form>
              </div>
            )
          )}
        </div>
      </main>
    </div>
  )
}
