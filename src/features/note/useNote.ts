import { useCallback, useSyncExternalStore } from 'react'
import { getNotes, saveNote, subscribeToNotes } from '../../data/repos/notesRepo'
import { useToast } from '../../shared/toast/ToastProvider'

const NOTE_ID = 'main'
const FALLBACK_ERROR = 'Could not save this note.'

export function useNote() {
  const { show } = useToast()
  const notes = useSyncExternalStore(subscribeToNotes, getNotes)
  const text = notes.get(NOTE_ID)?.text ?? ''

  /** Returns true if the note was saved. */
  const save = useCallback(
    (value: string) => {
      try {
        saveNote(NOTE_ID, value)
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
