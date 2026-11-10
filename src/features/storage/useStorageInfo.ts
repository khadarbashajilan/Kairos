import { useEffect, useState } from 'react'
import { useLiveQuery } from 'dexie-react-hooks'
import { countDailyTasks } from '../../data/repos/dailyTasksRepo'
import { countNotes } from '../../data/repos/notesRepo'

const POLL_INTERVAL_MS = 3000

type Estimate =
  | { status: 'loading' }
  | { status: 'unsupported' }
  | { status: 'ready'; usage: number; quota: number; persisted: boolean }

/** Live browser storage numbers for this site, plus stored row counts. */
export function useStorageInfo() {
  const [estimate, setEstimate] = useState<Estimate>({ status: 'loading' })
  const taskCount = useLiveQuery(countDailyTasks, [], 0)
  const noteCount = useLiveQuery(countNotes, [], 0)

  useEffect(() => {
    if (!navigator.storage?.estimate) {
      setEstimate({ status: 'unsupported' })
      return
    }

    let cancelled = false
    const read = async () => {
      const { usage = 0, quota = 0 } = await navigator.storage.estimate()
      const persisted = (await navigator.storage.persisted?.()) ?? false
      if (!cancelled) setEstimate({ status: 'ready', usage, quota, persisted })
    }

    void read()
    const timer = window.setInterval(() => void read(), POLL_INTERVAL_MS)
    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [])

  return { estimate, taskCount, noteCount }
}
