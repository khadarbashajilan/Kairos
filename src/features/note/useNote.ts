import { useNoteText } from '../../data/hooks'
import { saveNote } from '../../data/repos/notesRepo'

export function useNote() {
  const text = useNoteText()
  return { text, save: saveNote }
}
