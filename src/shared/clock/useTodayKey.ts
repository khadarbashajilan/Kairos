import { useEffect, useState } from 'react'
import { dayKeyOf, startOfNextDay } from '../dates/dayKey'

export function useTodayKey(): string {
  const [dayKey, setDayKey] = useState(() => dayKeyOf(new Date()))

  useEffect(() => {
    let timer = 0
    const schedule = () => {
      const ms = startOfNextDay(new Date()).getTime() - Date.now()
      timer = window.setTimeout(
        () => {
          setDayKey(dayKeyOf(new Date()))
          schedule()
        },
        Math.max(ms, 1000),
      )
    }
    schedule()
    return () => window.clearTimeout(timer)
  }, [])

  return dayKey
}
