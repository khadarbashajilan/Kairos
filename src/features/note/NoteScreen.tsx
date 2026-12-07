import { useId, useRef, useState } from 'react'
import { useNotes } from '../../data/hooks'
import { deleteNote, type Note } from '../../data/repos/notesRepo'
import { useToast } from '../../shared/toast/ToastProvider'
import { NoteEditor } from './NoteEditor'

export function NoteScreen() {
  const notes = useNotes()
  const { show } = useToast()
  const panelId = useId()
  const selectedTrigger = useRef<HTMLButtonElement>(null)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [previewVisible, setPreviewVisible] = useState(true)
  const [animatePreview, setAnimatePreview] = useState(false)
  const [editing, setEditing] = useState<Note | 'new' | null>(null)
  const selected = notes.find((note) => note.id === selectedId) ?? notes[0]
  const draft = editing === 'new' ? null : editing

  function togglePreview(noteId: string, fromPointer: boolean) {
    const isSelectedNote = selected?.id === noteId
    if (isSelectedNote && previewVisible) selectedTrigger.current?.focus()

    setAnimatePreview(fromPointer)
    setPreviewVisible(editing !== null || !isSelectedNote || !previewVisible)
    setSelectedId(noteId)
    setEditing(null)
  }

  function openSavedNote(note: Note) {
    setSelectedId(note.id)
    setPreviewVisible(true)
    setAnimatePreview(false)
    setEditing(null)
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
                aria-expanded={!editing && selected.id === note.id && previewVisible}
                aria-controls={editing ? undefined : panelId}
                onClick={(event) => togglePreview(note.id, event.detail > 0)}
              >
                {note.title}
              </button>
            </li>
          ))}
        </ul>
      )}
      {editing ? (
        <NoteEditor
          key={draft?.id ?? 'new'}
          note={draft}
          onSave={openSavedNote}
          onCancel={() => setEditing(null)}
        />
      ) : selected ? (
        <section
          id={panelId}
          className="note note-preview"
          hidden={!previewVisible}
          data-animate={animatePreview}
          inert={!previewVisible}
        >
          <h2>
            <button
              type="button"
              className="note-title"
              aria-label={(previewVisible ? 'Hide ' : 'Show ') + selected.title}
              aria-expanded={previewVisible}
              aria-controls={panelId}
              onClick={(event) => togglePreview(selected.id, event.detail > 0)}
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
