import { createMemoryStore } from '../createMemoryStore'

const {
  getSnapshot: getNoteText,
  subscribe: subscribeToNote,
  setSnapshot: setNoteText,
} = createMemoryStore('')

export { getNoteText, subscribeToNote }

export function saveNote(text: string): void {
  setNoteText(text.trim())
}
