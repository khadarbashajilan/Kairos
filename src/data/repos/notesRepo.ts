import { createMemoryStore } from '../createMemoryStore'

export interface Note {
  id: string
  title: string
  text: string
}

export const NOTE_MAX_LENGTH = 2000

const {
  getSnapshot: getNotes,
  subscribe: subscribeToNotes,
  setSnapshot: setNotes,
} = createMemoryStore<readonly Note[]>([])

export { getNotes, subscribeToNotes }

export function saveNote(title: string, text: string, id?: string): Note {
  const name = title.trim()
  if (!name) throw new Error('Enter a note title.')
  if (text.length > NOTE_MAX_LENGTH) {
    throw new Error('Keep the note at ' + NOTE_MAX_LENGTH + ' characters or fewer.')
  }

  const notes = getNotes()
  if (id !== undefined && !notes.some((note) => note.id === id)) {
    throw new Error('This note is unavailable.')
  }
  const saved = { id: id ?? crypto.randomUUID(), title: name, text: text.trim() }
  setNotes(
    id === undefined
      ? [...notes, saved]
      : notes.map((note) => (note.id === id ? saved : note)),
  )
  return saved
}

export function deleteNote(id: string) {
  const notes = getNotes()
  const index = notes.findIndex((note) => note.id === id)
  const deleted = notes[index]
  if (!deleted) throw new Error('This note is unavailable.')
  setNotes(notes.filter((note) => note.id !== id))

  return () => {
    const current = [...getNotes()]
    current.splice(index, 0, deleted)
    setNotes(current)
  }
}
