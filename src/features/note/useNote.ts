import { useCallback } from 'react'
import { useLiveQuery } from 'dexie-react-hooks'
import { getNote, saveNote } from '../../data/repos/notesRepo'
import { guardWrite } from '../../shared/errors/guardWrite'
import { useToast } from '../../shared/toast/ToastProvider'

const NOTE_ID = 'main'
const FALLBACK_ERROR = 'Could not save to this device.'

/** The pinned note. `text` is undefined while loading and '' when empty. */
export function useNote() {
  const { show } = useToast()
  const note = useLiveQuery(async () => (await getNote(NOTE_ID)) ?? null, [])
  const text = note === undefined ? undefined : (note?.text ?? '')

  /** Returns true if the note was saved. */
  const save = useCallback(
    async (value: string) => {
      try {
        await guardWrite(() => saveNote(NOTE_ID, value))
        return true
      } catch (error) {
        show(error instanceof Error ? error.message : FALLBACK_ERROR)
        return false
      }
    },
    [show],
  )

  return { text, save }
}
