import type {
  AnalysisPacket,
  Anomaly,
  AnomalyKind,
  AnomalySensor,
  BaselinePacket,
  SensorName,
} from '../../types/bioreactor'

interface AnalysisPanelProps {
  analysis: AnalysisPacket | null
  baseline: BaselinePacket | null
}

const SENSOR_LABELS: Record<SensorName, string> = {
  temp: 'Temperature',
  ph: 'pH',
  rpm: 'Stirring speed',
}

const SENSOR_UNITS: Record<SensorName, string> = {
  temp: '°C',
  ph: 'pH',
  rpm: 'RPM',
}

const KIND_LABELS: Record<AnomalyKind, string> = {
  point: 'Point anomalies',
  contextual: 'Contextual anomalies',
  collective: 'Collective shifts',
}

function formatValue(sensor: SensorName, value: number): string {
  return sensor === 'rpm' ? String(Math.round(value)) : value.toFixed(2)
}

function formatElapsed(milliseconds: number): string {
  const totalSeconds = Math.floor(milliseconds / 1000)
  const hours = Math.floor(totalSeconds / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  const seconds = totalSeconds % 60

  if (hours > 0) return `${hours}h ${minutes}m ${seconds}s`
  if (minutes > 0) return `${minutes}m ${seconds}s`
  return `${seconds}s`
}

function formatReason(reason: string, sensor: SensorName | null): string {
  switch (reason) {
    case 'updated':
      return 'Baseline updated from recent suitable readings.'
    case 'insufficient':
      return 'Not enough suitable readings to build a baseline yet.'
    case 'abnormal':
      return 'Baseline held: too many recent readings looked abnormal.'
    case 'shifted':
      return `Baseline held: ${sensor ? SENSOR_LABELS[sensor] : 'a sensor'} shifted too far from the current baseline.`
    default:
      return 'Waiting for the first baseline calculation.'
  }
}

function sensorLabel(sensor: AnomalySensor): string {
  return sensor === 'all' ? 'Combined sensor pattern' : SENSOR_LABELS[sensor]
}

function methodDescription(anomaly: Anomaly): string {
  switch (anomaly.method) {
    case 'modified z-score':
      return 'Individual reading outside its robust baseline range'
    case 'mahalanobis':
      return 'Unusual combination of sensor readings'
    case 'regression residual':
      return 'Reading inconsistent with the other sensors'
    case 'ewma shift up':
      return 'Sustained upward shift'
    case 'ewma shift down':
      return 'Sustained downward shift'
  }
}

function scoreLabel(method: Anomaly['method']): string {
  switch (method) {
    case 'modified z-score':
      return 'Modified z-score'
    case 'mahalanobis':
      return 'Mahalanobis D²'
    case 'regression residual':
      return 'Residual SD'
    case 'ewma shift up':
    case 'ewma shift down':
      return 'EWMA SD'
  }
}

function BaselineCard({ baseline }: { baseline: BaselinePacket }) {
  const { data } = baseline

  return (
    <div className="mt-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-medium text-white">Operating baseline</h3>
        <span className={`rounded-full px-3 py-1 text-xs ${
          data.updated
            ? 'bg-green-950 text-green-200'
            : 'bg-gray-700 text-gray-200'
        }`}>
          {data.updated ? 'Updated' : 'Current baseline'}
        </span>
      </div>

      <p className="mt-2 text-sm text-gray-300">
        {formatReason(data.reason, data.reason_sensor)}
      </p>

      <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-3">
        <div className="rounded-lg bg-gray-900 p-3">
          <dt className="text-gray-400">Training readings</dt>
          <dd className="mt-1 text-white">{data.training_rows ?? '—'}</dd>
        </div>
        <div className="rounded-lg bg-gray-900 p-3">
          <dt className="text-gray-400">Readings retained</dt>
          <dd className="mt-1 text-white">
            {data.training_fraction === null
              ? '—'
              : `${(data.training_fraction * 100).toFixed(1)}%`}
          </dd>
        </div>
        <div className="rounded-lg bg-gray-900 p-3">
          <dt className="text-gray-400">Baseline window</dt>
          <dd className="mt-1 text-white">
            {data.training_window
              ? `${formatElapsed(data.training_window.from_ms)} – ${formatElapsed(data.training_window.to_ms)}`
              : '—'}
          </dd>
        </div>
      </dl>

      {data.sensors && (
        <div className="mt-4 grid gap-3 md:grid-cols-3">
          {(['temp', 'ph', 'rpm'] as const).map((sensor) => {
            const statistics = data.sensors?.[sensor]
            if (!statistics) return null

            return (
              <article
                key={sensor}
                className="rounded-lg border border-gray-700 bg-gray-900 p-4"
              >
                <h4 className="font-medium text-white">{SENSOR_LABELS[sensor]}</h4>
                <dl className="mt-3 grid grid-cols-2 gap-x-3 gap-y-2 text-sm">
                  <dt className="text-gray-400">Median</dt>
                  <dd className="text-right text-gray-200">
                    {formatValue(sensor, statistics.median)} {SENSOR_UNITS[sensor]}
                  </dd>
                  <dt className="text-gray-400">Mean</dt>
                  <dd className="text-right text-gray-200">
                    {formatValue(sensor, statistics.mean)} {SENSOR_UNITS[sensor]}
                  </dd>
                  <dt className="text-gray-400">Std deviation</dt>
                  <dd className="text-right text-gray-200">
                    {formatValue(sensor, statistics.sd)} {SENSOR_UNITS[sensor]}
                  </dd>
                  <dt className="text-gray-400">MAD</dt>
                  <dd className="text-right text-gray-200">
                    {formatValue(sensor, statistics.mad)} {SENSOR_UNITS[sensor]}
                  </dd>
                  <dt className="text-gray-400">Statistical limits</dt>
                  <dd className="text-right text-gray-200">
                    {formatValue(sensor, statistics.lower_limit)} –{' '}
                    {formatValue(sensor, statistics.upper_limit)} {SENSOR_UNITS[sensor]}
                  </dd>
                </dl>
              </article>
            )
          })}
        </div>
      )}
      <p className="mt-3 text-xs text-gray-500">
        Limits are statistical anomaly thresholds, not safe operating limits.
        Baseline packet received {new Date(baseline.sent_at).toLocaleTimeString()}.
      </p>
    </div>
  )
}

function AnomalyCard({ anomaly }: { anomaly: Anomaly }) {
  const endTime = anomaly.end_elapsed_ms ?? anomaly.elapsed_ms
  const value = anomaly.sensor !== 'all' ? anomaly.value : null

  return (
    <li className="rounded-lg border border-amber-800 bg-amber-950/40 p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <p className="font-medium text-amber-100">
            {sensorLabel(anomaly.sensor)} · {KIND_LABELS[anomaly.kind]}
          </p>
          <p className="mt-1 text-sm text-amber-100/80">
            {methodDescription(anomaly)}
          </p>
        </div>
        <span className="rounded bg-amber-900/70 px-2 py-1 text-xs text-amber-100">
          {anomaly.method}
        </span>
      </div>

      <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-3">
        <div>
          <dt className="text-amber-100/60">Elapsed time</dt>
          <dd className="text-amber-50">
            {formatElapsed(anomaly.elapsed_ms)}
            {endTime !== anomaly.elapsed_ms && ` – ${formatElapsed(endTime)}`}
          </dd>
        </div>
        <div>
          <dt className="text-amber-100/60">{scoreLabel(anomaly.method)}</dt>
          <dd className="text-amber-50">{anomaly.score.toFixed(2)}</dd>
        </div>
        {value !== null && anomaly.sensor !== 'all' && (
          <div>
            <dt className="text-amber-100/60">Reading</dt>
            <dd className="text-amber-50">
              {formatValue(anomaly.sensor, value)} {SENSOR_UNITS[anomaly.sensor]}
            </dd>
          </div>
        )}
      </dl>
    </li>
  )
}

function AnalysisPanel({ analysis, baseline }: AnalysisPanelProps) {
  const anomalies = analysis?.data.anomalies ?? []
  const latestAnomalies = anomalies
    .map((anomaly, index) => ({ anomaly, index }))
    .sort((a, b) => a.anomaly.elapsed_ms - b.anomaly.elapsed_ms)
    .slice(-10)
    .reverse()

  return (
    <section className="mt-8 rounded-xl border border-gray-700 bg-gray-800 p-6">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-xl font-semibold text-white">Data analysis</h2>
        <p className="text-sm text-gray-400">
          {analysis
            ? `Analysis updated ${new Date(analysis.sent_at).toLocaleTimeString()}`
            : 'Waiting for analysis…'}
        </p>
      </div>

      {baseline ? (
        baseline.data.exists ? (
          <BaselineCard baseline={baseline} />
        ) : (
          <div className="mt-5 rounded-lg border border-yellow-800 bg-yellow-950/40 p-4">
            <h3 className="font-medium text-yellow-100">Baseline not ready</h3>
            <p className="mt-1 text-sm text-yellow-100/80">
              {formatReason(baseline.data.reason, baseline.data.reason_sensor)}
            </p>
            <p className="mt-2 text-xs text-yellow-100/60">
              Anomaly checks will begin once enough complete sensor samples are available.
            </p>
          </div>
        )
      ) : (
        <p className="mt-5 text-sm text-gray-400">
          Waiting for baseline status from the backend…
        </p>
      )}

      {analysis && (
        <div className="mt-6">
          {!analysis.data.baseline_exists && (
            <p className="mb-4 rounded-lg border border-gray-700 bg-gray-900 p-3 text-sm text-gray-300">
              Detection is inactive: {analysis.data.reading_count} complete
              sensor samples are available; at least 50 are needed to build a
              baseline. The backend retries baseline training about once a
              minute.
            </p>
          )}

          {analysis.data.baseline_exists && (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <article className="rounded-lg bg-gray-900 p-4">
                <p className="text-sm text-gray-400">Events in current window</p>
                <p className="mt-1 text-2xl font-semibold text-white">
                  {analysis.data.summary.total}
                </p>
              </article>
              {(['point', 'contextual', 'collective'] as const).map((kind) => (
                <article key={kind} className="rounded-lg bg-gray-900 p-4">
                  <p className="text-sm text-gray-400">{KIND_LABELS[kind]}</p>
                  <p className="mt-1 text-2xl font-semibold text-white">
                    {anomalies.filter((anomaly) => anomaly.kind === kind).length}
                  </p>
                </article>
              ))}
            </div>
          )}

          {analysis.data.window && (
            <p className="mt-3 text-xs text-gray-500">
              Analysis window: {formatElapsed(analysis.data.window.from_ms)} –{' '}
              {formatElapsed(analysis.data.window.to_ms)} (gateway elapsed time)
            </p>
          )}

          <div className="mt-6">
            <h3 className="font-medium text-white">Detected events</h3>
            {!analysis.data.baseline_exists ? (
              <p className="mt-2 text-sm text-gray-400">
                Event results will appear when the baseline is ready.
              </p>
            ) : latestAnomalies.length > 0 ? (
              <ul className="mt-3 space-y-3">
                {latestAnomalies.map(({ anomaly, index }) => (
                  <AnomalyCard
                    key={`${anomaly.elapsed_ms}-${anomaly.method}-${anomaly.sensor}-${index}`}
                    anomaly={anomaly}
                  />
                ))}
              </ul>
            ) : (
              <p className="mt-2 text-sm text-gray-400">
                No anomalies detected in the current readings.
              </p>
            )}
            {anomalies.length > 10 && (
              <p className="mt-2 text-sm text-gray-400">
                Showing the latest 10 of {anomalies.length} events.
              </p>
            )}
          </div>

          {Object.keys(analysis.data.summary.by_method).length > 0 && (
            <div className="mt-5">
              <h3 className="text-sm font-medium text-gray-300">Detection methods</h3>
              <ul className="mt-2 flex flex-wrap gap-2">
                {Object.entries(analysis.data.summary.by_method).map(([method, count]) => (
                  <li
                    key={method}
                    className="rounded-full border border-gray-700 px-3 py-1 text-xs text-gray-300"
                  >
                    {method}: {count}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </section>
  )
}

export default AnalysisPanel
