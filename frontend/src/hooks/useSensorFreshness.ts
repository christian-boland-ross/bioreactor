import { useEffect, useState } from 'react'

import type { SensorFreshness } from '../types/bioreactor'

const STALE_AFTER_MS = 5000

function useSensorFreshness(lastReceivedAt: number | null): SensorFreshness {
  const [now, setNow] = useState(() => performance.now())

  useEffect(() => {
    const interval = window.setInterval(() => {
      setNow(performance.now())
    }, 1000)

    return () => window.clearInterval(interval)
  }, [])

  if (lastReceivedAt === null) return 'waiting'
  return now - lastReceivedAt < STALE_AFTER_MS ? 'fresh' : 'stale'
}

export default useSensorFreshness
