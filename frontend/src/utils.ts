export function badgeColorForStatus(status: string): string {
  switch (status) {
    case 'resolved':
    case 'approved':
    case 'done':
    case 'active':
      return 'bg-emerald-50 text-emerald-700 border-emerald-200'
    case 'pr_ready':
    case 'awaiting_validation':
      return 'bg-blue-50 text-blue-700 border-blue-200'
    case 'awaiting_approval':
    case 'conflict_pending':
    case 'pending':
    case 'blocked':
      return 'bg-amber-50 text-amber-800 border-amber-200'
    case 'escalated':
    case 'reopened':
    case 'rejected':
    case 'failed':
    case 'outdated':
      return 'bg-rose-50 text-rose-700 border-rose-200'
    default:
      return 'bg-slate-100 text-slate-700 border-slate-200'
  }
}

export function badgeColorForClass(cls: string): string {
  switch (cls) {
    case 'bug':
      return 'bg-rose-50 text-rose-700 border-rose-200'
    case 'new_feature':
      return 'bg-indigo-50 text-indigo-700 border-indigo-200'
    case 'enhancement':
      return 'bg-sky-50 text-sky-700 border-sky-200'
    case 'config_operational':
      return 'bg-amber-50 text-amber-800 border-amber-200'
    case 'duplicate':
      return 'bg-purple-50 text-purple-700 border-purple-200'
    default:
      return 'bg-slate-100 text-slate-600 border-slate-200'
  }
}

export function formatTime(iso: string): string {
  try {
    return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
  } catch {
    return iso
  }
}

export const SCENARIOS = [
  {
    key: 's1',
    label: 'S1 · Ambiguous Bug',
    title: 'Collection dashboard showing incorrect numbers',
    message: 'The collection dashboard is showing incorrect numbers.',
    tag: 'Bug Fix',
  },
  {
    key: 's2',
    label: 'S2 · Ambiguous Req',
    title: 'Improve agent productivity with AI',
    message: 'We need AI to improve agent productivity.',
    tag: 'PM / PRD',
  },
  {
    key: 's3',
    label: 'S3 · Re-classification',
    title: 'Calls blocked after 7 PM IST',
    message: 'The system is not allowing agents to call customers after 7 PM. Please fix this.',
    tag: 'Compliance',
  },
  {
    key: 's5',
    label: 'S5 · Failed Fix & Escalate',
    title: 'Customers not receiving WhatsApp messages',
    message: 'Customers are not receiving WhatsApp messages.',
    tag: 'Escalation',
  },
  {
    key: 'rep',
    label: 'Existing Capability',
    title: 'Option to download reports',
    message: 'We need an option to download reports.',
    tag: 'Enhancement',
  },
]
