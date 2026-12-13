export type RoleName = 'ops_user' | 'product_manager' | 'engineer' | 'admin'

export interface RoleInfo {
  name: RoleName
  label: string
  permissions: string[]
}

export interface ClassificationEvent {
  from: string
  to: string
  confidence: number
  rationale: string
  timestamp: string
}

export interface CaseSummary {
  id: string
  title: string
  status: string
  classification: string
  classification_confidence: number
  classification_rationale: string
  classification_history: ClassificationEvent[]
  context: Record<string, unknown>
  missing_info: string[]
  sufficiency_score: number
  requester_role: string
  requester_name: string
  active_provider: string
  total_latency_ms: number
  total_tokens: number
  estimated_cost_usd: number
  created_at: string
  updated_at: string
}

export interface MessageItem {
  id: string
  case_id: string
  sender_role: 'user' | 'agent' | 'stakeholder' | 'system'
  sender_name: string
  content: string
  metadata: Record<string, unknown>
  created_at: string
}

export interface ToolTrace {
  id: string
  case_id: string
  tool_name: string
  input: Record<string, unknown>
  output: unknown
  status: 'ok' | 'error' | 'blocked_rbac'
  latency_ms: number
  created_at: string
}

export interface PatchItem {
  id: string
  case_id: string
  file_path: string
  branch_name: string
  attempt_number: number
  rationale: string
  diff_text: string
  test_passed: number
  test_output: string
  status: string
  created_at: string
}

export interface PrdVersion {
  id: string
  case_id: string
  version: number
  title: string
  status: string
  content: Record<string, unknown>
  agreed_decisions: string[]
  change_summary: string
  created_by: string
  created_at: string
}

export interface ConflictItem {
  id: string
  case_id: string
  topic: string
  existing_requirement: string
  existing_stakeholder: string
  new_requirement: string
  new_stakeholder: string
  status: 'open' | 'resolved'
  resolution_note?: string
  resolved_by?: string
  created_at: string
  resolved_at?: string
}

export interface TicketItem {
  id: string
  case_id: string
  title: string
  description: string
  ticket_type: string
  priority: string
  status: string
  assignee: string
  blocker?: string | null
  follow_up_note?: string | null
  acceptance_criteria: string[]
  created_at: string
  updated_at: string
}

export interface ApprovalItem {
  id: string
  case_id: string
  approval_type: string
  title: string
  summary: string
  required_role: string
  status: 'pending' | 'approved' | 'rejected'
  decision_note?: string
  decided_by?: string
  created_at: string
  decided_at?: string
}

export interface FeedbackItem {
  id: string
  case_id: string
  target_type: string
  original_value: string
  corrected_value: string
  note: string
  submitted_by: string
  created_at: string
}

export interface FullCase extends CaseSummary {
  messages: MessageItem[]
  tool_traces: ToolTrace[]
  prd_versions: PrdVersion[]
  conflicts: ConflictItem[]
  patches: PatchItem[]
  tickets: TicketItem[]
  approvals: ApprovalItem[]
  feedback: FeedbackItem[]
}

export interface KnowledgeDoc {
  id: string
  category: string
  title: string
  content: string
  tags: string
  source: string
  status: 'active' | 'outdated' | 'superseded'
  version: string
  created_at: string
}

export interface AuditEvent {
  id: string
  case_id?: string | null
  actor_role: string
  actor_name: string
  action: string
  details: Record<string, unknown>
  created_at: string
}

export interface EvalCaseResult {
  id: string
  name: string
  passed: boolean
  score: number
  latency_ms: number
  classification: string
  status: string
  tools_used: string[]
  checks: { check: string; passed: boolean; detail: string }[]
}

export interface EvalRun {
  id: string
  provider: string
  total_cases: number
  passed_cases: number
  avg_score: number
  avg_latency_ms: number
  results: EvalCaseResult[]
  created_at: string
}
