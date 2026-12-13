import React, { useState } from 'react'
import { AlertTriangle, CheckCircle2, FileText, ShieldAlert, ThumbsUp, ThumbsDown } from 'lucide-react'
import { FullCase, RoleName } from '../types'
import { badgeColorForStatus } from '../utils'

interface Props {
  activeCase: FullCase
  role: RoleName
  onDecideApproval: (approvalId: string, decision: 'approved' | 'rejected', note: string) => Promise<void>
  onResolveConflict: (conflictId: string, decision: 'keep_existing' | 'accept_new' | 'hybrid', note: string) => Promise<void>
}

export const PrdView: React.FC<Props> = ({ activeCase, role, onDecideApproval, onResolveConflict }) => {
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState<string | null>(null)

  const handleApproval = async (id: string, decision: 'approved' | 'rejected') => {
    setBusy(id)
    try {
      await onDecideApproval(id, decision, note || `${decision} by ${role}`)
      setNote('')
    } finally {
      setBusy(null)
    }
  }

  const handleConflict = async (id: string, decision: 'keep_existing' | 'accept_new' | 'hybrid') => {
    setBusy(id)
    try {
      await onResolveConflict(id, decision, note || `Resolved as ${decision} by ${role}`)
      setNote('')
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="space-y-6">
      {/* Human-in-the-loop Approvals */}
      <section className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-slate-900 mb-3 flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-amber-600" />
          Human-in-the-Loop Approvals ({activeCase.approvals.length})
        </h3>
        {activeCase.approvals.length === 0 ? (
          <p className="text-xs text-slate-500">No approvals requested for this case yet.</p>
        ) : (
          <div className="space-y-3">
            {activeCase.approvals.map((a) => (
              <div key={a.id} className="border border-slate-200 rounded-lg p-4 bg-slate-50/60">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
                  <div className="text-xs font-semibold text-slate-900">{a.title}</div>
                  <span className={`text-[11px] font-medium px-2 py-0.5 rounded-full border ${badgeColorForStatus(a.status)}`}>
                    {a.status} · requires {a.required_role}
                  </span>
                </div>
                <p className="text-xs text-slate-600 mb-3">{a.summary}</p>
                {a.status === 'pending' ? (
                  <div className="flex flex-wrap items-center gap-2">
                    <input
                      value={note}
                      onChange={(e) => setNote(e.target.value)}
                      placeholder="Optional reviewer note..."
                      className="flex-1 min-w-[180px] text-xs px-3 py-1.5 rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    />
                    <button
                      disabled={busy === a.id}
                      onClick={() => handleApproval(a.id, 'approved')}
                      className="inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-lg bg-emerald-600 text-white hover:bg-emerald-700 disabled:opacity-50"
                    >
                      <ThumbsUp className="w-3.5 h-3.5" /> Approve
                    </button>
                    <button
                      disabled={busy === a.id}
                      onClick={() => handleApproval(a.id, 'rejected')}
                      className="inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-lg bg-rose-600 text-white hover:bg-rose-700 disabled:opacity-50"
                    >
                      <ThumbsDown className="w-3.5 h-3.5" /> Reject
                    </button>
                  </div>
                ) : (
                  <p className="text-xs text-slate-500">
                    Decided by <strong>{a.decided_by}</strong> — {a.decision_note}
                  </p>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Stakeholder Conflicts */}
      {activeCase.conflicts.length > 0 && (
        <section className="bg-white border border-amber-200 rounded-xl p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-amber-900 mb-3 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-600" />
            Stakeholder Conflicts ({activeCase.conflicts.length})
          </h3>
          <div className="space-y-3">
            {activeCase.conflicts.map((c) => (
              <div key={c.id} className="border border-amber-200 bg-amber-50/40 rounded-lg p-4 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-amber-950">{c.topic}</span>
                  <span className={`text-[11px] px-2 py-0.5 rounded-full border ${badgeColorForStatus(c.status)}`}>
                    {c.status}
                  </span>
                </div>
                <div className="grid md:grid-cols-2 gap-3">
                  <div className="bg-white border border-slate-200 rounded-lg p-3">
                    <div className="text-[10px] font-semibold uppercase text-emerald-700 mb-1">
                      Preserved · {c.existing_stakeholder}
                    </div>
                    <p className="text-xs text-slate-700">{c.existing_requirement}</p>
                  </div>
                  <div className="bg-white border border-amber-300 rounded-lg p-3">
                    <div className="text-[10px] font-semibold uppercase text-amber-700 mb-1">
                      Contradictory · {c.new_stakeholder}
                    </div>
                    <p className="text-xs text-slate-700">{c.new_requirement}</p>
                  </div>
                </div>
                {c.status === 'open' ? (
                  <div className="flex flex-wrap gap-2">
                    <button
                      disabled={busy === c.id}
                      onClick={() => handleConflict(c.id, 'keep_existing')}
                      className="text-xs px-3 py-1.5 rounded-lg bg-slate-800 text-white hover:bg-slate-900"
                    >
                      Keep Agreed
                    </button>
                    <button
                      disabled={busy === c.id}
                      onClick={() => handleConflict(c.id, 'hybrid')}
                      className="text-xs px-3 py-1.5 rounded-lg bg-indigo-600 text-white hover:bg-indigo-700"
                    >
                      Adopt Hybrid
                    </button>
                    <button
                      disabled={busy === c.id}
                      onClick={() => handleConflict(c.id, 'accept_new')}
                      className="text-xs px-3 py-1.5 rounded-lg border border-amber-400 bg-white text-amber-900 hover:bg-amber-50"
                    >
                      Accept New
                    </button>
                  </div>
                ) : (
                  <p className="text-xs text-slate-600">
                    Resolved by <strong>{c.resolved_by}</strong>: {c.resolution_note}
                  </p>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Versioned PRDs */}
      <section className="space-y-4">
        <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
          <FileText className="w-4 h-4 text-slate-500" />
          PRD Versions ({activeCase.prd_versions.length})
        </h3>
        {activeCase.prd_versions.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-xl p-6 text-center text-xs text-slate-500">
            No PRD generated for this case yet. Try <strong>S2 · Ambiguous Req</strong> and answer the follow-up questions!
          </div>
        ) : (
          activeCase.prd_versions.map((prd) => (
            <div key={prd.id} className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <div>
                  <h4 className="text-sm font-semibold text-slate-900">
                    v{prd.version} — {prd.title}
                  </h4>
                  <p className="text-xs text-slate-500">{prd.change_summary}</p>
                </div>
                <span className={`text-xs font-medium px-2.5 py-0.5 rounded-full border ${badgeColorForStatus(prd.status)}`}>
                  {prd.status}
                </span>
              </div>

              {/* Agreed Decisions */}
              {prd.agreed_decisions.length > 0 && (
                <div className="bg-emerald-50/70 border border-emerald-200 rounded-lg p-3">
                  <div className="text-[11px] font-semibold uppercase tracking-wide text-emerald-800 mb-1.5 flex items-center gap-1">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Preserved Agreed Decisions
                  </div>
                  <ul className="list-disc pl-4 space-y-1 text-xs text-emerald-950">
                    {prd.agreed_decisions.map((d, i) => (
                      <li key={i}>{d}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Structured Content */}
              <div className="grid md:grid-cols-2 gap-3 text-xs">
                {Object.entries(prd.content).map(([k, v]) => (
                  <div key={k} className="bg-slate-50 border border-slate-200 rounded-lg p-3">
                    <div className="text-[10px] font-semibold uppercase tracking-wide text-slate-500 mb-1">
                      {k.replace(/_/g, ' ')}
                    </div>
                    {Array.isArray(v) ? (
                      <ul className="list-disc pl-4 space-y-1 text-slate-700">
                        {v.map((item, idx) => (
                          <li key={idx}>{typeof item === 'string' ? item : JSON.stringify(item)}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-slate-700">{String(v)}</p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          ))
        )}
      </section>
    </div>
  )
}
