import DashboardLayout from './components/layout/DashboardLayout'
import MetricPanel from './components/layout/MetricPanel'
import useSensorData from './hooks/useSensorData'
import useSetpoints from './hooks/useSetpoints'

function App() {
  const {
    packets,
    latestPacket,
    connection,
    gatewayStatus,
    sensorFreshness,
  } = useSensorData()
  const {
    confirmedSetpoints,
    requests,
    submitSetpoint,
  } = useSetpoints()

  if (!latestPacket) {
    return (
      <DashboardLayout
        connection={connection}
        gatewayStatus={gatewayStatus}
        sensorFreshness={sensorFreshness}
      >
        <div className="text-white">
          Waiting for sensor data...
        </div>
      </DashboardLayout>
    )
  }
  
  return (
    <DashboardLayout
      connection={connection}
      gatewayStatus={gatewayStatus}
      sensorFreshness={sensorFreshness}
    >
      <div className="w-[80%] mx-auto">
        <h2 className="text-2xl font-semibold text-white">
          Bioreactor Overview
        </h2>

        <p className="mt-2 text-gray-400">
          Monitor and control bioreactor operating parameters.
        </p>

        {sensorFreshness === 'stale' && (
          <p
            className="mt-4 rounded border border-yellow-700 bg-yellow-950 px-4 py-3 text-yellow-200"
            role="status"
          >
            Sensor data is stale. Displaying the last received readings; no new
            data has arrived for 5 seconds.
          </p>
        )}

        <div className="mt-8 space-y-8">
          <MetricPanel
            title="Temperature"
            value={latestPacket.temperature}
            unit="°C"
            status={latestPacket.temperature === null ? 'warning' : 'normal'}
            confirmedSetpoint={confirmedSetpoints.temperature}
            requestedSetpoint={requests.temperature?.request.value ?? null}
            requestStatus={requests.temperature?.status ?? null}
            data={packets}
            metric="temperature"
            colour="#38bdf8"
            onSubmit={(value) => submitSetpoint('temperature', value)}
          />

          <MetricPanel
            title="pH"
            value={latestPacket.ph}
            unit="pH"
            status="warning"
            confirmedSetpoint={confirmedSetpoints.ph}
            requestedSetpoint={requests.ph?.request.value ?? null}
            requestStatus={requests.ph?.status ?? null}
            data={packets}
            metric="ph"
            colour="#a78bfa"
            onSubmit={(value) => submitSetpoint('ph', value)}
          />

          <MetricPanel
            title="Stirring Speed"
            value={latestPacket.stirringSpeed}
            unit="RPM"
            status="normal"
            confirmedSetpoint={confirmedSetpoints.stirringSpeed}
            requestedSetpoint={requests.stirringSpeed?.request.value ?? null}
            requestStatus={requests.stirringSpeed?.status ?? null}
            data={packets}
            metric="stirringSpeed"
            colour="#34d399"
            onSubmit={(value) => submitSetpoint('stirringSpeed', value)}
          />
        </div>
      </div>  
    </DashboardLayout>
  )
}

export default App