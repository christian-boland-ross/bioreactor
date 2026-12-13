// A packet containing all sensor readings at a particular time
export interface SensorPacket {
  timestamp: string
  ph: number | null
  temperature: number | null
  stirringSpeed: number
}

export type GatewayStatus = 'online' | 'offline' | 'unknown'

export interface GatewayStatusPacket {
  type: 'gateway_status'
  status: GatewayStatus
}

export type SensorName = 'temp' | 'ph' | 'rpm'

export interface PacketEnvelope<TType extends string, TData> {
  type: TType
  version: 1
  sent_at: number
  data: TData
}

export type BaselineReason =
  | 'none'
  | 'updated'
  | 'insufficient'
  | 'abnormal'
  | 'shifted'

export interface BaselineSensor {
  mean: number
  sd: number
  median: number
  mad: number
  lower_limit: number
  upper_limit: number
}

export interface BaselinePacketData {
  exists: boolean
  updated: boolean
  reason: BaselineReason
  reason_sensor: SensorName | null
  training_rows: number | null
  training_fraction: number | null
  training_window: {
    from_ms: number
    to_ms: number
  } | null
  sensors: Record<SensorName, BaselineSensor> | null
}

export type BaselinePacket = PacketEnvelope<'baseline', BaselinePacketData>

export type AnomalyKind = 'point' | 'contextual' | 'collective'

export type AnomalySensor = SensorName | 'all'

export interface Anomaly {
  kind: AnomalyKind
  method:
    | 'modified z-score'
    | 'mahalanobis'
    | 'regression residual'
    | 'ewma shift up'
    | 'ewma shift down'
  sensor: AnomalySensor
  elapsed_ms: number
  end_elapsed_ms: number | null
  value: number | null
  score: number
}

export interface AnalysisPacketData {
  baseline_exists: boolean
  window: {
    from_ms: number
    to_ms: number
  } | null
  reading_count: number
  anomalies: Anomaly[]
  summary: {
    total: number
    by_method: Record<string, number>
  }
}

export type AnalysisPacket = PacketEnvelope<'analysis', AnalysisPacketData>

export type SensorFreshness = 'waiting' | 'fresh' | 'stale'

// A setpoint for a particular operating parameter
export interface Setpoint {
  value: number
  unit: string
  updatedAt: string
}

// Current connection and operating status of the bioreactor
export interface BioreactorStatus {
  connection: 'connected' | 'disconnected' | 'connecting'
  operatingState: 'running' | 'stopped' | 'paused' | 'error'
  lastUpdated: string
}

// All the current setpoints and status of the bioreactor
export interface BioreactorData {
  temperatureSetpoint: Setpoint
  phSetpoint: Setpoint
  stirringSpeedSetpoint: Setpoint

  status: BioreactorStatus
}

// A request to change a setpoint
export interface SetpointRequest {
  parameter: 'temperature' | 'ph' | 'stirringSpeed'
  value: number
}

// Possible states of a setpoint request
export type SetpointRequestStatus = 'pending' | 'accepted' | 'rejected'

// A setpoint request and its current status
export interface SetpointRequestState {
  request: SetpointRequest
  status: SetpointRequestStatus
}