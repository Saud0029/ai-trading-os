import { BookOpen } from 'lucide-react'
import { useLearningHistory } from '@/hooks/useLearningHistory'
import { Lesson } from '@/lib/api'

function PnlCell({ value }: { value: number }) {
  const formatted = value >= 0 ? `+$${value.toFixed(2)}` : `-$${Math.abs(value).toFixed(2)}`
  return (
    <span className={`font-mono text-[11px] ${value >= 0 ? 'text-accent-green' : 'text-red-400'}`}>
      {formatted}
    </span>
  )
}

function LessonRow({ lesson }: { lesson: Lesson }) {
  return (
    <tr className="border-b border-border-subtle hover:bg-surface-800/30">
      <td className="px-3 py-2 font-mono text-[11px] text-slate-300 max-w-xs truncate" title={lesson.pattern}>
        {lesson.pattern}
      </td>
      <td className="px-3 py-2 font-mono text-[11px] text-slate-400 text-right">
        {lesson.occurrences}
      </td>
      <td className="px-3 py-2 text-right">
        <PnlCell value={lesson.avg_pnl_impact} />
      </td>
      <td className="px-3 py-2 font-mono text-[10px] text-slate-500">
        {new Date(lesson.last_seen_at).toLocaleDateString()}
      </td>
    </tr>
  )
}

export function LearningHistorySection() {
  const { lessons, loading } = useLearningHistory(50)

  return (
    <div className="panel">
      <div className="panel-header flex items-center gap-2">
        <BookOpen size={14} className="text-accent-blue" />
        <span className="panel-title">Learning History</span>
        <span className="font-mono text-[10px] text-slate-600 ml-1">{lessons.length} patterns</span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="border-b border-border-subtle">
              {['Pattern', 'Occurrences', 'Avg PnL Impact', 'Last Seen'].map((h) => (
                <th
                  key={h}
                  className="px-3 py-2 text-left font-mono text-[10px] text-slate-600 uppercase tracking-wider"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading && lessons.length === 0 ? (
              <tr>
                <td colSpan={4} className="px-3 py-6 text-center font-mono text-[11px] text-slate-600">
                  Loading…
                </td>
              </tr>
            ) : lessons.length === 0 ? (
              <tr>
                <td colSpan={4} className="px-3 py-6 text-center font-mono text-[11px] text-slate-600">
                  No lessons yet — the learning agent will populate this after trades
                </td>
              </tr>
            ) : (
              lessons.map((l) => <LessonRow key={l.lesson_id} lesson={l} />)
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
