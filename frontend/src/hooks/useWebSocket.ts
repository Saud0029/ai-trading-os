import { useEffect, useState } from 'react'
import { tradingWS } from '@/lib/ws'

export function useWebSocket() {
  const [connected, setConnected] = useState(false)

  useEffect(() => {
    tradingWS.connect()
    const unsub = tradingWS.onStatus(setConnected)
    return unsub
  }, [])

  return { connected }
}
