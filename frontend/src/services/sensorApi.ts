import type { SensorPacket } from '../types/bioreactor'

const API_BASE_URL = 'http://localhost:3000/api'

export async function fetchLatestSensorPacket(): Promise<SensorPacket> {
  const response = await fetch(`${API_BASE_URL}/sensors/latest`)

  if (!response.ok) {
    throw new Error(`Failed to fetch sensor data: ${response.status}`)
  }

  const packet: SensorPacket = await response.json()

  return packet
}