import { useEffect, useState } from 'react'
import { tradingWS } from '@/lib/ws'

export interface LivePrice {
  symbol: string
  price: number
  changePercent: number
  high24h: number
  low24h: number
  updatedAt: Date
}

type PriceMap = Record<string, LivePrice>

export function useLivePrices(): PriceMap {
  const [prices, setPrices] = useState<PriceMap>({})

  useEffect(() => {
    tradingWS.connect()
    return tradingWS.onMessage((raw) => {
      const msg = raw as { event?: string; data?: Record<string, unknown> }
      if (msg.event !== 'integration:market_tick') return
      const d = msg.data
      if (!d) return
      const sym = d.symbol as string
      if (!sym) return
      setPrices((prev) => ({
        ...prev,
        [sym]: {
          symbol: sym,
          price: d.price as number,
          changePercent: d.price_change_pct as number,
          high24h: d.high_24h as number,
          low24h: d.low_24h as number,
          updatedAt: new Date(),
        },
      }))
    })
  }, [])

  return prices
}
