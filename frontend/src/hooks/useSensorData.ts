import { useEffect, useState } from 'react'

import type {
  AnalysisPacket,
  Anomaly,
  AnomalyKind,
  AnomalySensor,
  BaselinePacket,
  BaselineReason,
  BaselineSensor,
  GatewayStatus,
  GatewayStatusPacket,
  SensorName,
  SensorFreshness,
  SensorPacket,
} from '../types/bioreactor'
import { createWebSocket } from '../services/websocketClient'
import useSensorFreshness from './useSensorFreshness'

type ConnectionStatus = 'connected' | 'disconnected' | 'connecting'

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value)
}

function isSensorName(value: unknown): value is SensorName {
  return value === 'temp' || value === 'ph' || value === 'rpm'
}

function isGatewayStatusPacket(data: unknown): data is GatewayStatusPacket {
  if (!isRecord(data)) return false

  return (
    data.type === 'gateway_status' &&
    (data.status === 'online' ||
      data.status === 'offline' ||
      data.status === 'unknown')
  )
}

function isFiniteNumberOrNull(value: unknown): value is number | null {
  return value === null || isFiniteNumber(value)
}

function isSensorPacket(data: unknown): data is SensorPacket {
  if (!isRecord(data)) return false

  return (
    typeof data.timestamp === 'string' &&
    isFiniteNumberOrNull(data.temperature) &&
    isFiniteNumberOrNull(data.ph) &&
    isFiniteNumber(data.stirringSpeed)
  )
}

function isBaselineReason(value: unknown): value is BaselineReason {
  return (
    value === 'none' ||
    value === 'updated' ||
    value === 'insufficient' ||
    value === 'abnormal' ||
    value === 'shifted'
  )
}

function isBaselineSensor(value: unknown): value is BaselineSensor {
  if (!isRecord(value)) return false

  return (
    isFiniteNumber(value.mean) &&
    isFiniteNumber(value.sd) &&
    isFiniteNumber(value.median) &&
    isFiniteNumber(value.mad) &&
    isFiniteNumber(value.lower_limit) &&
    isFiniteNumber(value.upper_limit)
  )
}

function isWindow(value: unknown): value is { from_ms: number; to_ms: number } {
  if (!isRecord(value)) return false
  return isFiniteNumber(value.from_ms) && isFiniteNumber(value.to_ms)
}

function isBaselinePacket(data: unknown): data is BaselinePacket {
  if (
    !isRecord(data) ||
    data.type !== 'baseline' ||
    data.version !== 1 ||
    !isFiniteNumber(data.sent_at) ||
    !isRecord(data.data)
  ) {
    return false
  }

  const baseline = data.data
  if (
    typeof baseline.exists !== 'boolean' ||
    typeof baseline.updated !== 'boolean' ||
    !isBaselineReason(baseline.reason) ||
    !(baseline.reason_sensor === null || isSensorName(baseline.reason_sensor)) ||
    !(baseline.training_rows === null || (
      Number.isInteger(baseline.training_rows) &&
      typeof baseline.training_rows === 'number'
    )) ||
    !(baseline.training_fraction === null || isFiniteNumber(baseline.training_fraction)) ||
    !(baseline.training_window === null || isWindow(baseline.training_window))
  ) {
    return false
  }

  if (!baseline.exists) return baseline.sensors === null
  if (!isRecord(baseline.sensors)) return false

  return (
    isBaselineSensor(baseline.sensors.temp) &&
    isBaselineSensor(baseline.sensors.ph) &&
    isBaselineSensor(baseline.sensors.rpm)
  )
}

function isAnomalyKind(value: unknown): value is AnomalyKind {
  return value === 'point' || value === 'contextual' || value === 'collective'
}

function isAnomalySensor(value: unknown): value is AnomalySensor {
  return isSensorName(value) || value === 'all'
}

function isAnomaly(value: unknown): value is Anomaly {
  if (!isRecord(value)) return false

  return (
    isAnomalyKind(value.kind) &&
    (
      value.method === 'modified z-score' ||
      value.method === 'mahalanobis' ||
      value.method === 'regression residual' ||
      value.method === 'ewma shift up' ||
      value.method === 'ewma shift down'
    ) &&
    isAnomalySensor(value.sensor) &&
    isFiniteNumber(value.elapsed_ms) &&
    (value.end_elapsed_ms === null || isFiniteNumber(value.end_elapsed_ms)) &&
    (value.value === null || isFiniteNumber(value.value)) &&
    isFiniteNumber(value.score)
  )
}

function isAnalysisPacket(data: unknown): data is AnalysisPacket {
  if (
    !isRecord(data) ||
    data.type !== 'analysis' ||
    data.version !== 1 ||
    !isFiniteNumber(data.sent_at) ||
    !isRecord(data.data)
  ) {
    return false
  }

  const analysis = data.data
  if (
    typeof analysis.baseline_exists !== 'boolean' ||
    !(analysis.window === null || isWindow(analysis.window)) ||
    !Number.isInteger(analysis.reading_count) ||
    typeof analysis.reading_count !== 'number' ||
    !Array.isArray(analysis.anomalies) ||
    !analysis.anomalies.every(isAnomaly) ||
    !isRecord(analysis.summary) ||
    !Number.isInteger(analysis.summary.total) ||
    typeof analysis.summary.total !== 'number' ||
    !isRecord(analysis.summary.by_method)
  ) {
    return false
  }

  return Object.values(analysis.summary.by_method).every(isFiniteNumber)
}

function useSensorData() {
  const [packets, setPackets] = useState<SensorPacket[]>([])
  const [latestPacket, setLatestPacket] = useState<SensorPacket | null>(null)
  const [gatewayStatus, setGatewayStatus] = useState<GatewayStatus>('unknown')
  const [baseline, setBaseline] = useState<BaselinePacket | null>(null)
  const [analysis, setAnalysis] = useState<AnalysisPacket | null>(null)
  const [lastReceivedAt, setLastReceivedAt] = useState<number | null>(null)
  const [connection, setConnection] =
    useState<ConnectionStatus>('connecting')
  const sensorFreshness: SensorFreshness = useSensorFreshness(lastReceivedAt)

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
        setPackets([])
        setLatestPacket(null)
        setGatewayStatus('unknown')
        setBaseline(null)
        setAnalysis(null)
        setLastReceivedAt(null)
      }

      function handleMessage(event: MessageEvent) {
        try {
          const data: unknown = JSON.parse(event.data)

          if (isGatewayStatusPacket(data)) {
            setGatewayStatus(data.status)
            return
          }

          if (isBaselinePacket(data)) {
            setBaseline(data)
            return
          }

          if (isAnalysisPacket(data)) {
            setAnalysis(data)
            return
          }

          if (!isSensorPacket(data)) {
            console.error('Received invalid sensor packet:', data)
            return
          }

          setLatestPacket(data)
          setLastReceivedAt(performance.now())

          setPackets((previous) =>
            [...previous, data].slice(-50)
          )
        } catch (error) {
          console.error('Failed to parse WebSocket message:', error)
        }
      }

      function handleClose() {
        setConnection('disconnected')
        setGatewayStatus('unknown')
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
    gatewayStatus,
    baseline,
    analysis,
    sensorFreshness,
  }
}

export default useSensorData