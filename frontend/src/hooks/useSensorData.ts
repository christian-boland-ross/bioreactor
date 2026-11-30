import { useEffect, useState } from 'react'

import type { SensorPacket } from '../types/bioreactor'
import { getWebSocket } from '../services/websocketClient'

type ConnectionStatus = 'connected' | 'disconnected' | 'connecting'

function isSensorPacket(data: unknown): data is SensorPacket {
  if (typeof data !== 'object' || data === null) return false

  const packet = data as Record<string, unknown>

  return (
    typeof packet.timestamp === 'string' &&
    typeof packet.temperature === 'number' &&
    Number.isFinite(packet.temperature) &&
    typeof packet.ph === 'number' &&
    Number.isFinite(packet.ph) &&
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
    const socket = getWebSocket()

    function handleOpen() {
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
    }

    function handleError(error: Event) {
      console.error('WebSocket error:', error)
    }

    socket.addEventListener('open', handleOpen)
    socket.addEventListener('message', handleMessage)
    socket.addEventListener('close', handleClose)
    socket.addEventListener('error', handleError)

    if (socket.readyState === WebSocket.OPEN) {
      setConnection('connected')
    }

    return () => {
      socket.removeEventListener('open', handleOpen)
      socket.removeEventListener('message', handleMessage)
      socket.removeEventListener('close', handleClose)
      socket.removeEventListener('error', handleError)
    }
  }, [])

  return {
    packets,
    latestPacket,
    connection,
  }
}

export default useSensorData