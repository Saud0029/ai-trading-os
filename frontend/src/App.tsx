import { useState } from 'react'
import Dashboard from '@/pages/Dashboard'
import Backtests from '@/pages/Backtests'

export default function App() {
  const [page, setPage] = useState<'dashboard' | 'backtests'>('dashboard')

  if (page === 'backtests') {
    return <Backtests onNavigatePage={setPage} />
  }
  return <Dashboard onNavigatePage={setPage} />
}
