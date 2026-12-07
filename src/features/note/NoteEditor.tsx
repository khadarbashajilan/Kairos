import type { FormEvent } from 'react'
import { NOTE_MAX_LENGTH, saveNote, type Note } from '../../data/repos/notesRepo'
import { useToast } from '../../shared/toast/ToastProvider'

interface NoteEditorProps {
  note: Note | null
  onSave: (note: Note) => void
  onCancel: () => void
}

export function NoteEditor({ note, onSave, onCancel }: NoteEditorProps) {
  const { show } = useToast()

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)

    try {
      const savedNote = saveNote(
        String(fields.get('title') ?? ''),
        String(fields.get('text') ?? ''),
        note?.id,
      )
      onSave(savedNote)
      show('Note saved')
    } catch (error) {
      show(error instanceof Error ? error.message : 'Could not save this note.')
    }
  }

  return (
    <section className="note">
      <h2>{note ? 'Edit note' : 'New note'}</h2>
      <form className="note-editor" onSubmit={submit}>
        <label>
          Note title
          <input name="title" defaultValue={note?.title} required />
        </label>
        <label>
          Note text
          <textarea
            name="text"
            rows={5}
            defaultValue={note?.text}
            maxLength={NOTE_MAX_LENGTH}
          />
        </label>
        <div className="row">
          <button type="submit">Save note</button>
          <button type="button" onClick={onCancel}>
            Cancel
          </button>
        </div>
      </form>
    </section>
  )
}
