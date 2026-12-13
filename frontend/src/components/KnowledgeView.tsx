import React, { useState } from 'react'
import { BookOpen, Plus } from 'lucide-react'
import { KnowledgeDoc } from '../types'
import { badgeColorForStatus } from '../utils'

interface Props {
  docs: KnowledgeDoc[]
  onAdd: (payload: { category: string; title: string; content: string; tags: string; status: string }) => Promise<void>
}

export const KnowledgeView: React.FC<Props> = ({ docs, onAdd }) => {
  const [title, setTitle] = useState('')
  const [content, setContent] = useState('')
  const [category, setCategory] = useState('business_rule')
  const [tags, setTags] = useState('')
  const [showForm, setShowForm] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!title.trim() || !content.trim()) return
    await onAdd({ category, title, content, tags, status: 'active' })
    setTitle('')
    setContent('')
    setTags('')
    setShowForm(false)
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-slate-500" />
          Knowledge Base &amp; Continuous Learning ({docs.length})
        </h3>
        <button
          onClick={() => setShowForm((v) => !v)}
          className="inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-lg bg-slate-900 text-white hover:bg-slate-800"
        >
          <Plus className="w-3.5 h-3.5" /> Add Rule / Doc
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white border border-slate-200 rounded-xl p-4 space-y-3 shadow-sm">
          <div className="grid md:grid-cols-2 gap-3">
            <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Title" className="text-xs px-3 py-2 rounded-lg border border-slate-300" required />
            <select value={category} onChange={(e) => setCategory(e.target.value)} className="text-xs px-3 py-2 rounded-lg border border-slate-300">
              <option value="business_rule">Business Rule</option>
              <option value="resolved_bug">Resolved Bug</option>
              <option value="historical_prd">Historical PRD</option>
              <option value="product_doc">Product Doc</option>
              <option value="feedback_correction">Feedback Correction</option>
            </select>
          </div>
          <textarea value={content} onChange={(e) => setContent(e.target.value)} rows={3} placeholder="Content..." className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300" required />
          <input value={tags} onChange={(e) => setTags(e.target.value)} placeholder="Comma-separated tags (e.g., dialer,compliance)" className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300" />
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setShowForm(false)} className="text-xs px-3 py-1.5 rounded-lg border border-slate-300">Cancel</button>
            <button type="submit" className="text-xs px-3 py-1.5 rounded-lg bg-indigo-600 text-white">Save</button>
          </div>
        </form>
      )}

      <div className="grid md:grid-cols-2 gap-3">
        {docs.map((d) => (
          <div key={d.id} className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-2">
            <div className="flex items-start justify-between gap-2">
              <div>
                <span className="text-[10px] font-mono text-slate-400">{d.id} · {d.category}</span>
                <h4 className="text-xs font-semibold text-slate-900 mt-0.5">{d.title}</h4>
              </div>
              <span className={`text-[10px] font-medium px-2 py-0.5 rounded-full border shrink-0 ${badgeColorForStatus(d.status)}`}>
                {d.status}
              </span>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">{d.content}</p>
            <div className="text-[10px] text-slate-400">Source: {d.source} · v{d.version}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
