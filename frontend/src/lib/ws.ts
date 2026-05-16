type Handler = (data: unknown) => void
type StatusHandler = (connected: boolean) => void

class TradingWebSocket {
  private socket: WebSocket | null = null
  private handlers = new Set<Handler>()
  private statusHandlers = new Set<StatusHandler>()
  private timer: ReturnType<typeof setTimeout> | null = null
  private readonly url: string

  constructor(url: string) {
    this.url = url
  }

  connect(): void {
    if (this.socket?.readyState === WebSocket.OPEN) return

    this.socket = new WebSocket(this.url)

    this.socket.onopen = () => {
      if (this.timer) { clearTimeout(this.timer); this.timer = null }
      this.statusHandlers.forEach(h => h(true))
    }

    this.socket.onmessage = ({ data }) => {
      try {
        const parsed: unknown = JSON.parse(data as string)
        this.handlers.forEach(h => h(parsed))
      } catch { /* ignore malformed */ }
    }

    this.socket.onclose = () => {
      this.statusHandlers.forEach(h => h(false))
      this.timer = setTimeout(() => this.connect(), 3000)
    }

    this.socket.onerror = () => this.socket?.close()
  }

  onMessage(fn: Handler): () => void {
    this.handlers.add(fn)
    return () => this.handlers.delete(fn)
  }

  onStatus(fn: StatusHandler): () => void {
    this.statusHandlers.add(fn)
    return () => this.statusHandlers.delete(fn)
  }

  disconnect(): void {
    if (this.timer) clearTimeout(this.timer)
    this.socket?.close()
  }
}

const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
export const tradingWS = new TradingWebSocket(`${proto}://${window.location.host}/ws`)
