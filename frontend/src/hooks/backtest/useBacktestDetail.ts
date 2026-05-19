import { useCallback, useEffect, useState } from 'react'
import { api, BacktestRunDetail, BacktestTradeFilters, BacktestTradeRecord } from '@/lib/api'
import { tradingWS } from '@/lib/ws'

export function useBacktestDetail(id: string | null) {
  const [run, setRun] = useState<BacktestRunDetail | null>(null)
  const [trades, setTrades] = useState<BacktestTradeRecord[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchDetail = useCallback(async () => {
    if (!id) return
    setLoading(true)
    try {
      const [runData, tradeData] = await Promise.all([
        api.backtest.getRun(id),
        api.backtest.getTrades(id),
      ])
      setRun(runData)
      setTrades(tradeData)
      setError(null)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load run details')
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => {
    void fetchDetail()
  }, [fetchDetail])

  useEffect(() => {
    if (!id) return
    return tradingWS.onMessage((raw) => {
      try {
        const event = raw as { type: string; data?: { run_id?: string } }
        if (event.type === 'backtest:completed' && event.data?.run_id === id) {
          void fetchDetail()
        }
      } catch {
        // ignore
      }
    })
  }, [id, fetchDetail])

  const refetchTrades = useCallback(async (filters?: BacktestTradeFilters) => {
    if (!id) return
    try {
      const data = await api.backtest.getTrades(id, filters)
      setTrades(data)
    } catch {
      // ignore
    }
  }, [id])

  return { run, trades, loading, error, refetch: fetchDetail, refetchTrades }
}
