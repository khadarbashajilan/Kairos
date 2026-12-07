import { useId, useRef, useState, type FormEvent } from 'react'
import { useNotes } from '../../data/hooks'
import {
  deleteNote,
  NOTE_MAX_LENGTH,
  saveNote,
  type Note,
} from '../../data/repos/notesRepo'
import { useToast } from '../../shared/toast/ToastProvider'

export function NoteScreen() {
  const notes = useNotes()
  const { show } = useToast()
  const panelId = useId()
  const selectedTrigger = useRef<HTMLButtonElement>(null)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [visible, setVisible] = useState(true)
  const [animate, setAnimate] = useState(false)
  const [editing, setEditing] = useState<Note | 'new' | null>(null)
  const selected = notes.find((note) => note.id === selectedId) ?? notes[0]
  const draft = editing === 'new' ? null : editing

  function toggle(noteId: string, pointer: boolean) {
    if (selected?.id === noteId && visible) selectedTrigger.current?.focus()
    setAnimate(pointer)
    setVisible(editing !== null || selected?.id !== noteId || !visible)
    setSelectedId(noteId)
    setEditing(null)
  }

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    try {
      const note = saveNote(
        String(fields.get('title') ?? ''),
        String(fields.get('text') ?? ''),
        draft?.id,
      )
      setSelectedId(note.id)
      setVisible(true)
      setAnimate(false)
      setEditing(null)
      show('Note saved')
    } catch (error) {
      show(error instanceof Error ? error.message : 'Could not save this note.')
    }
  }

  function remove(id: string) {
    show('Note deleted', deleteNote(id))
  }

  return (
    <div>
      <h1>Notes</h1>
      <div className="row">
        <button type="button" onClick={() => setEditing('new')}>
          Add note
        </button>
      </div>
      {notes.length > 0 && (
        <ul className="list note-list" aria-label="Saved notes">
          {notes.map((note) => (
            <li key={note.id}>
              <button
                type="button"
                ref={selected.id === note.id ? selectedTrigger : undefined}
                aria-current={selected.id === note.id}
                aria-expanded={!editing && selected.id === note.id && visible}
                aria-controls={editing ? undefined : panelId}
                onClick={(event) => toggle(note.id, event.detail > 0)}
              >
                {note.title}
              </button>
            </li>
          ))}
        </ul>
      )}
      {editing ? (
        <section className="note">
          <h2>{editing === 'new' ? 'New note' : 'Edit note'}</h2>
          <form className="note-editor" key={draft?.id ?? 'new'} onSubmit={save}>
            <label>
              Note title
              <input name="title" defaultValue={draft?.title} required />
            </label>
            <label>
              Note text
              <textarea
                name="text"
                rows={5}
                defaultValue={draft?.text}
                maxLength={NOTE_MAX_LENGTH}
              />
            </label>
            <div className="row">
              <button type="submit">Save note</button>
              <button type="button" onClick={() => setEditing(null)}>
                Cancel
              </button>
            </div>
          </form>
        </section>
      ) : selected ? (
        <section
          id={panelId}
          className="note note-preview"
          hidden={!visible}
          data-animate={animate}
          inert={!visible}
        >
          <h2>
            <button
              type="button"
              className="note-title"
              aria-label={(visible ? 'Hide ' : 'Show ') + selected.title}
              aria-expanded={visible}
              aria-controls={panelId}
              onClick={(event) => toggle(selected.id, event.detail > 0)}
            >
              {selected.title}
            </button>
          </h2>
          <p className="note-text">{selected.text}</p>
          <div className="row">
            <button type="button" onClick={() => setEditing(selected)}>
              Edit note
            </button>
            <button type="button" onClick={() => remove(selected.id)}>
              Delete note
            </button>
          </div>
        </section>
      ) : (
        <p className="muted">No notes yet.</p>
      )}
    </div>
  )
}
