import {
  AuditEvent,
  CaseSummary,
  EvalRun,
  FullCase,
  KnowledgeDoc,
  RoleInfo,
  RoleName,
  TicketItem,
} from './types'

async function request<T>(path: string, role: RoleName, options: RequestInit = {}): Promise<T> {
  const res = await fetch(path, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      'X-User-Role': role,
      ...(options.headers || {}),
    },
  })
  if (!res.ok) {
    let msg = `HTTP ${res.status}`
    try {
      const err = await res.json()
      msg = err.detail || msg
    } catch {
      // ignore
    }
    throw new Error(msg)
  }
  return res.json()
}

export const api = {
  health: (role: RoleName) =>
    request<{ ok: boolean; provider: string; roles: RoleInfo[] }>('/api/health', role),
  listCases: (role: RoleName) => request<CaseSummary[]>('/api/cases', role),
  getCase: (role: RoleName, id: string) => request<FullCase>(`/api/cases/${id}`, role),
  createCase: (role: RoleName, title: string, message: string, requester_name: string) =>
    request<FullCase>('/api/cases', role, {
      method: 'POST',
      body: JSON.stringify({ title, message, requester_name }),
    }),
  sendMessage: (
    role: RoleName,
    caseId: string,
    message: string,
    sender_name: string,
    as_stakeholder = false
  ) =>
    request<FullCase>(`/api/cases/${caseId}/messages`, role, {
      method: 'POST',
      body: JSON.stringify({ message, sender_name, as_stakeholder }),
    }),
  reopenCase: (role: RoleName, caseId: string, follow_up_note: string) =>
    request<FullCase>(`/api/cases/${caseId}/reopen`, role, {
      method: 'POST',
      body: JSON.stringify({ follow_up_note }),
    }),
  decideApproval: (
    role: RoleName,
    approvalId: string,
    decision: 'approved' | 'rejected',
    note: string,
    actor_name: string
  ) =>
    request<FullCase>(`/api/approvals/${approvalId}/decide`, role, {
      method: 'POST',
      body: JSON.stringify({ decision, note, actor_name }),
    }),
  resolveConflict: (
    role: RoleName,
    conflictId: string,
    decision: 'keep_existing' | 'accept_new' | 'hybrid',
    resolution_note: string,
    actor_name: string
  ) =>
    request<FullCase>(`/api/conflicts/${conflictId}/resolve`, role, {
      method: 'POST',
      body: JSON.stringify({ decision, resolution_note, actor_name }),
    }),
  listTickets: (role: RoleName) => request<TicketItem[]>('/api/tickets', role),
  updateTicket: (role: RoleName, ticketId: string, updates: Partial<TicketItem>) =>
    request<TicketItem>(`/api/tickets/${ticketId}`, role, {
      method: 'PATCH',
      body: JSON.stringify(updates),
    }),
  submitFeedback: (
    role: RoleName,
    caseId: string,
    original_value: string,
    corrected_value: string,
    note: string
  ) =>
    request<FullCase>(`/api/cases/${caseId}/feedback`, role, {
      method: 'POST',
      body: JSON.stringify({
        target_type: 'classification',
        original_value,
        corrected_value,
        note,
        actor_name: role,
      }),
    }),
  listKnowledge: (role: RoleName) => request<KnowledgeDoc[]>('/api/knowledge', role),
  createKnowledge: (
    role: RoleName,
    payload: { category: string; title: string; content: string; tags: string; status: string }
  ) =>
    request<KnowledgeDoc>('/api/knowledge', role, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  listAudit: (role: RoleName, caseId?: string) =>
    request<AuditEvent[]>(caseId ? `/api/audit?case_id=${caseId}` : '/api/audit', role),
  listEvals: (role: RoleName) => request<EvalRun[]>('/api/evals', role),
  runEvals: (role: RoleName) => request<EvalRun>('/api/evals/run', role, { method: 'POST' }),
}
