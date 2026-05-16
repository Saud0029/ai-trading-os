import { useEffect, useState } from 'react'
import { tradingWS } from '@/lib/ws'

interface FeedEntry {
  id: number
  time: string
  type: 'system' | 'info' | 'warn'
  message: string
}

let _id = 0

export function ActivityFeed() {
  const [entries, setEntries] = useState<FeedEntry[]>([
    {
      id: ++_id,
      time: new Date().toISOString(),
      type: 'system',
      message: 'System initialized — paper mode active',
    },
  ])

  useEffect(() => {
    return tradingWS.onMessage(data => {
      setEntries(prev => [
        {
          id: ++_id,
          time: new Date().toISOString(),
          type: 'info',
          message: JSON.stringify(data),
        },
        ...prev.slice(0, 49),
      ])
    })
  }, [])

  const typeColor: Record<FeedEntry['type'], string> = {
    system: 'text-slate-500',
    info: 'text-accent-blue',
    warn: 'text-accent-amber',
  }

  return (
    <div className="panel p-5 flex flex-col h-full">
      <span className="panel-header mb-4">Activity Log</span>
      <div className="flex-1 overflow-y-auto space-y-1 min-h-0">
        {entries.map(entry => (
          <div key={entry.id} className="flex gap-3 py-1">
            <span className="font-mono text-[10px] text-slate-600 flex-shrink-0 pt-px">
              {new Date(entry.time).toLocaleTimeString('en-GB', {
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit',
              })}
            </span>
            <span className={`font-mono text-[12px] leading-relaxed ${typeColor[entry.type]}`}>
              {entry.message}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}
