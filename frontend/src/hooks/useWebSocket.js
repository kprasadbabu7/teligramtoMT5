import { useEffect, useRef, useCallback } from 'react'

export function useWebSocket(onMessage) {
  const ws = useRef(null)
  const onMsg = useRef(onMessage)
  onMsg.current = onMessage

  const connect = useCallback(() => {
    const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const url = `${proto}://${window.location.host}/ws`
    ws.current = new WebSocket(url)

    ws.current.onmessage = (e) => {
      try {
        const payload = JSON.parse(e.data)
        onMsg.current?.(payload.event, payload.data)
      } catch {}
    }

    ws.current.onclose = () => {
      setTimeout(connect, 3000) // auto-reconnect
    }
  }, [])

  useEffect(() => {
    connect()
    return () => ws.current?.close()
  }, [connect])
}
