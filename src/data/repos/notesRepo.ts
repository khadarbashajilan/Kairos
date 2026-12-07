import { createMemoryStore } from '../createMemoryStore'
import type { Note } from '../types'

const {
  getSnapshot: getNotes,
  subscribe: subscribeToNotes,
  setSnapshot: setNotes,
} = createMemoryStore<ReadonlyMap<string, Note>>(new Map())

export { getNotes, subscribeToNotes }

/** Saves the note. Empty text removes it. */
export function saveNote(id: string, text: string): void {
  const notes = new Map(getNotes())
  const value = text.trim()
  if (value) {
    notes.set(id, { id, text: value, updatedAt: new Date().toISOString() })
  } else {
    notes.delete(id)
  }
  setNotes(notes)
}
