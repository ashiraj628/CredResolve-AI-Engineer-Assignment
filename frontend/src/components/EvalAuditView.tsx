import React, { useState } from 'react'
import { Play, CheckCircle2, XCircle, Activity, ShieldCheck } from 'lucide-react'
import { AuditEvent, EvalRun } from '../types'
import { formatTime } from '../utils'

interface Props {
  evalRuns: EvalRun[]
  auditEvents: AuditEvent[]
  onRunEval: () => Promise<void>
}

export const EvalAuditView: React.FC<Props> = ({ evalRuns, auditEvents, onRunEval }) => {
  const [running, setRunning] = useState(false)
  const latest = evalRuns[0]

  const handleRun = async () => {
    setRunning(true)
    try {
      await onRunEval()
    } finally {
      setRunning(false)
    }
  }

  return (
    <div className="space-y-6">
      <section className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
              <Activity className="w-4 h-4 text-indigo-600" />
              AI Evaluation Harness
            </h3>
            <p className="text-xs text-slate-500">Runs all 8 test cases (5 mandatory scenarios + edge cases) against isolated sandbox DBs &amp; pytest.</p>
          </div>
          <button
            disabled={running}
            onClick={handleRun}
            className="inline-flex items-center gap-1.5 text-xs font-medium px-3.5 py-2 rounded-lg bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5" /> {running ? 'Running Evals...' : 'Run Evaluation'}
          </button>
        </div>

        {latest ? (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <div className="bg-slate-50 border border-slate-200 rounded-lg p-3">
                <div className="text-[10px] font-semibold uppercase text-slate-500">Pass Rate</div>
                <div className="text-lg font-bold text-emerald-700">{latest.passed_cases} / {latest.total_cases}</div>
              </div>
              <div className="bg-slate-50 border border-slate-200 rounded-lg p-3">
                <div className="text-[10px] font-semibold uppercase text-slate-500">Avg Score</div>
                <div className="text-lg font-bold text-slate-900">{Math.round(latest.avg_score * 100)}%</div>
              </div>
              <div className="bg-slate-50 border border-slate-200 rounded-lg p-3">
                <div className="text-[10px] font-semibold uppercase text-slate-500">Avg Latency</div>
                <div className="text-lg font-bold text-slate-900">{latest.avg_latency_ms}ms</div>
              </div>
              <div className="bg-slate-50 border border-slate-200 rounded-lg p-3">
                <div className="text-[10px] font-semibold uppercase text-slate-500">Provider</div>
                <div className="text-lg font-bold text-indigo-700 uppercase">{latest.provider}</div>
              </div>
            </div>

            <div className="space-y-2">
              {latest.results.map((r) => (
                <div key={r.id} className="border border-slate-200 rounded-lg p-3 bg-slate-50/50">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      {r.passed ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                      ) : (
                        <XCircle className="w-4 h-4 text-rose-600" />
                      )}
                      <span className="text-xs font-semibold text-slate-800">{r.id}: {r.name}</span>
                    </div>
                    <span className="text-[11px] text-slate-500">score={r.score} · {r.latency_ms}ms</span>
                  </div>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {r.checks.map((c, idx) => (
                      <span
                        key={idx}
                        title={c.detail}
                        className={`text-[10px] px-2 py-0.5 rounded border ${c.passed ? 'bg-emerald-50 text-emerald-700 border-emerald-200' : 'bg-rose-50 text-rose-700 border-rose-200'}`}
                      >
                        {c.passed ? '✓' : '✗'} {c.check}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </>
        ) : (
          <p className="text-xs text-slate-500">Click <strong>Run Evaluation</strong> to execute the suite and persist results.</p>
        )}
      </section>

      {/* Immutable Audit Log */}
      <section className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-slate-900 mb-3 flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-slate-500" />
          Audit Log ({auditEvents.length} events)
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-[11px] text-slate-500 uppercase">
                <th className="py-2 pr-3">Time</th>
                <th className="py-2 pr-3">Actor / Role</th>
                <th className="py-2 pr-3">Action</th>
                <th className="py-2 pr-3">Case</th>
                <th className="py-2">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {auditEvents.slice(0, 40).map((ev) => (
                <tr key={ev.id}>
                  <td className="py-2 pr-3 text-slate-400 whitespace-nowrap">{formatTime(ev.created_at)}</td>
                  <td className="py-2 pr-3 whitespace-nowrap">
                    <span className="font-medium text-slate-800">{ev.actor_name}</span>{' '}
                    <span className="text-[10px] text-slate-400">({ev.actor_role})</span>
                  </td>
                  <td className="py-2 pr-3 font-mono text-[11px] text-indigo-700">{ev.action}</td>
                  <td className="py-2 pr-3 font-mono text-[11px] text-slate-500">{ev.case_id || '—'}</td>
                  <td className="py-2 text-slate-600 max-w-xs truncate">{JSON.stringify(ev.details)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
