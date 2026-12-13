import React from 'react'
import { ClipboardList, AlertCircle, RotateCcw } from 'lucide-react'
import { TicketItem } from '../types'
import { badgeColorForStatus } from '../utils'

interface Props {
  tickets: TicketItem[]
  onUpdateStatus: (ticketId: string, status: string) => Promise<void>
}

export const TicketsView: React.FC<Props> = ({ tickets, onUpdateStatus }) => {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
          <ClipboardList className="w-4 h-4 text-slate-500" />
          Owned Tickets &amp; Follow-Ups ({tickets.length})
        </h3>
      </div>

      {tickets.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-xl p-8 text-center text-xs text-slate-500">
          No tickets created yet. Start a scenario from the left sidebar.
        </div>
      ) : (
        <div className="grid gap-3">
          {tickets.map((t) => (
            <div key={t.id} className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-2.5">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-[11px] font-mono text-slate-400">{t.id}</span>
                    <span className={`text-[10px] font-semibold uppercase px-2 py-0.5 rounded-full border ${t.priority === 'critical' ? 'bg-rose-50 text-rose-700 border-rose-200' : t.priority === 'high' ? 'bg-amber-50 text-amber-800 border-amber-200' : 'bg-slate-100 text-slate-700 border-slate-200'}`}>
                      {t.priority}
                    </span>
                    <span className="text-[11px] text-slate-500">{t.ticket_type}</span>
                  </div>
                  <h4 className="text-sm font-semibold text-slate-900 mt-1">{t.title}</h4>
                </div>
                <span className={`text-xs font-medium px-2.5 py-0.5 rounded-full border ${badgeColorForStatus(t.status)}`}>
                  {t.status}
                </span>
              </div>

              <p className="text-xs text-slate-600">{t.description}</p>

              {t.blocker && (
                <div className="flex items-start gap-2 text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">
                  <AlertCircle className="w-3.5 h-3.5 mt-0.5 shrink-0" />
                  <span><strong>Blocker:</strong> {t.blocker}</span>
                </div>
              )}

              {t.follow_up_note && (
                <p className="text-xs text-slate-500"><strong>Follow-up:</strong> {t.follow_up_note}</p>
              )}

              {t.acceptance_criteria.length > 0 && (
                <ul className="list-disc pl-4 text-xs text-slate-600 space-y-0.5">
                  {t.acceptance_criteria.map((ac, i) => (
                    <li key={i}>{ac}</li>
                  ))}
                </ul>
              )}

              <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100">
                <span className="text-[11px] text-slate-500">Assignee: <strong className="text-slate-700">{t.assignee}</strong></span>
                <div className="flex gap-1.5">
                  {t.status !== 'in_progress' && t.status !== 'done' && (
                    <button onClick={() => onUpdateStatus(t.id, 'in_progress')} className="text-[11px] px-2.5 py-1 rounded-md border border-slate-300 bg-white hover:bg-slate-50">
                      Start
                    </button>
                  )}
                  {t.status !== 'done' && (
                    <button onClick={() => onUpdateStatus(t.id, 'done')} className="text-[11px] px-2.5 py-1 rounded-md bg-emerald-600 text-white hover:bg-emerald-700">
                      Mark Done
                    </button>
                  )}
                  {t.status === 'done' && (
                    <button onClick={() => onUpdateStatus(t.id, 'reopened')} className="inline-flex items-center gap-1 text-[11px] px-2.5 py-1 rounded-md border border-rose-300 text-rose-700 hover:bg-rose-50">
                      <RotateCcw className="w-3 h-3" /> Reopen
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
