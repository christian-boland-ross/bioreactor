import type { GatewayStatus, SensorFreshness } from '../../types/bioreactor'

interface HeaderProps {
  connection: 'connected' | 'disconnected' | 'connecting'
  gatewayStatus: GatewayStatus
  sensorFreshness: SensorFreshness
}

type StatusTone = 'good' | 'bad' | 'unknown' | 'pending'

const toneStyles: Record<StatusTone, { dot: string; text: string }> = {
  good: { dot: 'bg-green-500', text: 'text-green-400' },
  bad: { dot: 'bg-red-500', text: 'text-red-400' },
  unknown: { dot: 'bg-gray-500', text: 'text-gray-400' },
  pending: { dot: 'bg-yellow-500', text: 'text-yellow-400' },
}

function StatusIndicator({
  label,
  tone,
}: {
  label: string
  tone: StatusTone
}) {
  const styles = toneStyles[tone]

  return (
    <div className="flex items-center gap-2">
      <span className={`h-2 w-2 rounded-full ${styles.dot}`} />
      <span className={`text-xs ${styles.text}`}>{label}</span>
    </div>
  )
}

function Header({ connection, gatewayStatus, sensorFreshness }: HeaderProps) {
  const connectionLabels = {
    connected: 'Connected',
    disconnected: 'Disconnected',
    connecting: 'Connecting',
  }
  const connectionTones: Record<typeof connection, StatusTone> = {
    connected: 'good',
    disconnected: 'bad',
    connecting: 'pending',
  }
  const gatewayLabels = {
    online: 'Online',
    offline: 'Offline',
    unknown: 'Unknown',
  }
  const gatewayTones: Record<GatewayStatus, StatusTone> = {
    online: 'good',
    offline: 'bad',
    unknown: 'unknown',
  }
  const freshnessLabels = {
    waiting: 'Waiting',
    fresh: 'Fresh',
    stale: 'Stale',
  }
  const freshnessTones: Record<SensorFreshness, StatusTone> = {
    waiting: 'pending',
    fresh: 'good',
    stale: 'bad',
  }

  return (
    <header className="flex flex-wrap items-center justify-between gap-4 border-b border-gray-700 px-8 py-4">
      <h1 className="text-xl font-semibold text-white">
        Bioreactor Dashboard
      </h1>

      <div
        aria-label="System status"
        aria-live="polite"
        className="flex flex-wrap items-center gap-x-5 gap-y-2"
        role="status"
      >
        <StatusIndicator
          label={`Dashboard link: ${connectionLabels[connection]}`}
          tone={connectionTones[connection]}
        />
        <StatusIndicator
          label={`Gateway: ${gatewayLabels[gatewayStatus]}`}
          tone={gatewayTones[gatewayStatus]}
        />
        <StatusIndicator
          label={`Sensor data: ${freshnessLabels[sensorFreshness]}`}
          tone={freshnessTones[sensorFreshness]}
        />
      </div>
    </header>
  )
}

export default Header