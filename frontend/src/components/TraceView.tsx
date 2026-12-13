import React from 'react'
import { CheckCircle2, XCircle, GitBranch, Terminal, Clock, AlertTriangle } from 'lucide-react'
import { FullCase } from '../types'
import { badgeColorForClass, formatTime } from '../utils'

interface Props {
  activeCase: FullCase
}

export const TraceView: React.FC<Props> = ({ activeCase }) => {
  return (
    <div className="space-y-6">
      {/* Classification History */}
      <section className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-slate-900">Classification &amp; Re-evaluation History</h3>
          <span className={`text-xs font-medium px-2.5 py-0.5 rounded-full border ${badgeColorForClass(activeCase.classification)}`}>
            {activeCase.classification} ({Math.round(activeCase.classification_confidence * 100)}%)
          </span>
        </div>
        <p className="text-xs text-slate-600 mb-4">{activeCase.classification_rationale || 'Gathering context...'}</p>

        {activeCase.classification_history.length > 0 && (
          <div className="space-y-2 border-l-2 border-slate-200 pl-4 ml-1">
            {activeCase.classification_history.map((h, i) => (
              <div key={i} className="relative bg-slate-50 border border-slate-200 rounded-lg p-3">
                <div className="flex items-center justify-between gap-2 mb-1">
                  <div className="text-xs font-medium text-slate-800">
                    <span className="text-slate-400">{h.from}</span> → <span className="text-indigo-700 font-semibold">{h.to}</span>
                    {h.from !== 'undetermined' && h.from !== h.to && (
                      <span className="ml-2 inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 text-[10px]">
                        <AlertTriangle className="w-3 h-3" /> Revisited
                      </span>
                    )}
                  </div>
                  <span className="text-[11px] text-slate-400">{formatTime(h.timestamp)} · {Math.round(h.confidence * 100)}%</span>
                </div>
                <p className="text-xs text-slate-600">{h.rationale}</p>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Patches & Real Unified Diffs */}
      {activeCase.patches.length > 0 && (
        <section className="space-y-4">
          <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
            <GitBranch className="w-4 h-4 text-slate-500" />
            Sandboxed Patches &amp; Pytest Verification ({activeCase.patches.length})
          </h3>
          {activeCase.patches.map((p) => (
            <div key={p.id} className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 bg-slate-50 border-b border-slate-200">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono font-semibold text-slate-800">{p.branch_name}</span>
                  <span className="text-xs text-slate-500">Attempt #{p.attempt_number}</span>
                  <span className="text-xs text-slate-400">{p.file_path}</span>
                </div>
                <div className="flex items-center gap-2">
                  {p.test_passed ? (
                    <span className="inline-flex items-center gap-1 text-xs font-medium px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Pytest Passed
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-xs font-medium px-2.5 py-0.5 rounded-full bg-rose-50 text-rose-700 border border-rose-200">
                      <XCircle className="w-3.5 h-3.5" /> Pytest Failed
                    </span>
                  )}
                  <span className="text-[11px] uppercase tracking-wide text-slate-500 font-medium">{p.status}</span>
                </div>
              </div>
              <div className="p-4 space-y-3">
                <p className="text-xs text-slate-600"><strong>Rationale:</strong> {p.rationale}</p>
                <div>
                  <div className="text-[11px] font-medium text-slate-500 uppercase tracking-wide mb-1">Unified Diff</div>
                  <pre className="text-[11px] leading-relaxed bg-slate-900 text-slate-100 p-3 rounded-lg overflow-x-auto max-h-64">
                    {p.diff_text || '(No diff)'}
                  </pre>
                </div>
                <div>
                  <div className="text-[11px] font-medium text-slate-500 uppercase tracking-wide mb-1">Test Output</div>
                  <pre className={`text-[11px] leading-relaxed p-3 rounded-lg overflow-x-auto max-h-44 border ${p.test_passed ? 'bg-emerald-50/70 text-emerald-900 border-emerald-200' : 'bg-rose-50/70 text-rose-900 border-rose-200'}`}>
                    {p.test_output}
                  </pre>
                </div>
              </div>
            </div>
          ))}
        </section>
      )}

      {/* Tool Call Trace */}
      <section className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-slate-900 mb-3 flex items-center gap-2">
          <Terminal className="w-4 h-4 text-slate-500" />
          Tool Execution Trace ({activeCase.tool_traces.length} calls)
        </h3>
        {activeCase.tool_traces.length === 0 ? (
          <p className="text-xs text-slate-500">No tool calls recorded yet.</p>
        ) : (
          <div className="space-y-2">
            {activeCase.tool_traces.map((t) => (
              <details key={t.id} className="group border border-slate-200 rounded-lg bg-slate-50/70">
                <summary className="flex items-center justify-between gap-2 px-3 py-2 cursor-pointer select-none">
                  <div className="flex items-center gap-2">
                    <span className={`w-2 h-2 rounded-full ${t.status === 'ok' ? 'bg-emerald-500' : 'bg-rose-500'}`} />
                    <span className="text-xs font-mono font-semibold text-slate-800">{t.tool_name}</span>
                  </div>
                  <div className="flex items-center gap-3 text-[11px] text-slate-500">
                    <span className="inline-flex items-center gap-1"><Clock className="w-3 h-3" /> {t.latency_ms}ms</span>
                    <span className="uppercase">{t.status}</span>
                  </div>
                </summary>
                <div className="px-3 pb-3 pt-1 space-y-2 border-t border-slate-200 bg-white rounded-b-lg">
                  <div>
                    <div className="text-[10px] font-semibold text-slate-400 uppercase">Input</div>
                    <pre className="text-[11px] bg-slate-50 p-2 rounded overflow-x-auto">{JSON.stringify(t.input, null, 2)}</pre>
                  </div>
                  <div>
                    <div className="text-[10px] font-semibold text-slate-400 uppercase">Output</div>
                    <pre className="text-[11px] bg-slate-50 p-2 rounded overflow-x-auto max-h-48">{JSON.stringify(t.output, null, 2)}</pre>
                  </div>
                </div>
              </details>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
