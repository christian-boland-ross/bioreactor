import { useEffect, useState } from 'react'

import type { SensorPacket } from '../types/bioreactor'
import { createWebSocket } from '../services/websocketClient'

type ConnectionStatus = 'connected' | 'disconnected' | 'connecting'

function isFiniteNumberOrNull(value: unknown): value is number | null {
  return value === null || (
    typeof value === 'number' && Number.isFinite(value)
  )
}

function isSensorPacket(data: unknown): data is SensorPacket {
  if (typeof data !== 'object' || data === null) return false

  const packet = data as Record<string, unknown>

  return (
    typeof packet.timestamp === 'string' &&
    isFiniteNumberOrNull(packet.temperature) &&
    isFiniteNumberOrNull(packet.ph) &&
    typeof packet.stirringSpeed === 'number' &&
    Number.isFinite(packet.stirringSpeed)
  )
}

function useSensorData() {
  const [packets, setPackets] = useState<SensorPacket[]>([])
  const [latestPacket, setLatestPacket] = useState<SensorPacket | null>(null)
  const [connection, setConnection] =
    useState<ConnectionStatus>('connecting')

  useEffect(() => {
    let socket: WebSocket | null = null
    let reconnectTimeout: number | undefined
    let reconnectAttempt = 0
    let disposed = false

    function connect() {
      if (disposed) return

      setConnection('connecting')
      const currentSocket = createWebSocket()
      socket = currentSocket

      function handleOpen() {
        reconnectAttempt = 0
        setConnection('connected')
      }

      function handleMessage(event: MessageEvent) {
        try {
          const data: unknown = JSON.parse(event.data)

          if (!isSensorPacket(data)) {
            console.error('Received invalid sensor packet:', data)
            return
          }

          setLatestPacket(data)

          setPackets((previous) =>
            [...previous, data].slice(-50)
          )
        } catch (error) {
          console.error('Failed to parse WebSocket message:', error)
        }
      }

      function handleClose() {
        setConnection('disconnected')
        if (disposed) return

        const delay = Math.min(1000 * 2 ** reconnectAttempt, 10000)
        reconnectAttempt += 1
        reconnectTimeout = window.setTimeout(connect, delay)
      }

      function handleError(error: Event) {
        console.error('WebSocket error:', error)
      }

      currentSocket.addEventListener('open', handleOpen)
      currentSocket.addEventListener('message', handleMessage)
      currentSocket.addEventListener('close', handleClose)
      currentSocket.addEventListener('error', handleError)

      if (currentSocket.readyState === WebSocket.OPEN) {
        handleOpen()
      }
    }

    const initialConnectTimeout = window.setTimeout(connect, 0)

    return () => {
      disposed = true
      if (initialConnectTimeout !== undefined) {
        window.clearTimeout(initialConnectTimeout)
      }
      if (reconnectTimeout !== undefined) {
        window.clearTimeout(reconnectTimeout)
      }
      socket?.close()
    }
  }, [])

  return {
    packets,
    latestPacket,
    connection,
  }
}

export default useSensorData