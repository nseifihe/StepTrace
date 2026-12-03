import React, { useEffect, useRef, useState } from 'react'

// Same words and colours as the flags in the code panel, so a card and its lines read as one thing.
const TAG = { vague: 'Model decided', missing: 'Model added' }
const CLOSED_TAG = { explained: 'Explained', revealed: 'Reason given by the tutor' }

/**
 * Key decisions that the model made for the learner (check statuses "vague" and "missing").
 * The check shows what the model chose, so the learner could copy it into the pseudocode without thought.
 * Each decision therefore opens a short exchange: the learner explains why the decision is necessary, and a tutor
 * model accepts the explanation or returns a hint. After the last failed answer the tutor gives the reason itself.
 * `items` are the decisions raised so far for this task; `closed` maps a decision id to 'explained' or 'revealed'.
 */
export default function Decisions({ items, closed, chats, onSend, onHover }) {
  if (!items.length) return null
  const open = items.filter((d) => !closed[d.id]).length
  return (
    <section className="decisions">
      <div className="decisions-head">
        <span className="label">Decisions the model made</span>
        <span className={'count' + (open ? '' : ' ok')}>{open ? `${open} to explain` : 'All closed'}</span>
        <span className="d">Your steps did not state these. Explain why each one is necessary.</span>
      </div>
      {items.map((d) => (
        <Card key={d.id} d={d} state={closed[d.id]} chat={chats[d.id]} onSend={onSend} onHover={onHover} />
      ))}
    </section>
  )
}

function Card({ d, state, chat, onSend, onHover }) {
  const [draft, setDraft] = useState('')
  const messages = chat?.messages || []
  const busy = !!chat?.busy
  const done = !!state
  const left = chat?.attemptsLeft
  const log = useRef(null)
  useEffect(() => { if (log.current) log.current.scrollTop = log.current.scrollHeight }, [messages.length, busy])

  const send = async () => {
    const text = draft.trim()
    if (!text || busy || done) return
    setDraft('')
    if (!(await onSend(d.id, text))) setDraft(text) // the request failed: give the answer back
  }
  const onKey = (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() } }
  const where = d.lines?.length ? ` (line${d.lines.length > 1 ? 's' : ''} ${d.lines.join(', ')})` : ''

  return (
    <div className={'decision ' + (d.status || '') + (done ? ' ' + state : '')} onMouseEnter={() => onHover(d)} onMouseLeave={() => onHover(null)}>
      <div className="decision-top">
        {state === 'explained'
          ? <span className="check"><svg width="14" height="14" viewBox="0 0 20 20"><path d="M4 10.5 L8.2 14.5 L16 6" fill="none" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round"/></svg></span>
          : <span className="bang">{state === 'revealed' ? 'i' : '!'}</span>}
        <div className="decision-text">
          <div className="h">{d.decision}</div>
          {d.message && <div className="d">{d.message}{where}</div>}
        </div>
        <span className="decision-tag">{done ? CLOSED_TAG[state] : TAG[d.status] || 'Model decided'}</span>
      </div>
      <div className="chat" ref={log}>
        <div className="msg tutor"><span className="who">Tutor</span>{d.question}</div>
        {messages.map((m, i) => (
          <div key={i} className={'msg ' + m.role + (m.accepted ? ' accepted' : '') + (m.revealed ? ' revealed' : '')}>
            <span className="who">{m.role === 'learner' ? 'You' : 'Tutor'}</span>{m.text}
          </div>
        ))}
        {busy && <div className="msg tutor pending"><span className="who">Tutor</span>Reading your answer…</div>}
      </div>
      {chat?.error && <div className="chat-error">The tutor did not answer: {chat.error}. Send your answer again.</div>}
      {!done && (
        <div className="chat-input">
          <textarea value={draft} onChange={(e) => setDraft(e.target.value)} onKeyDown={onKey} rows={2}
            placeholder="Explain in your own words why this is necessary." disabled={busy} />
          <button className="btn-primary" onClick={send} disabled={busy || !draft.trim()}>Send</button>
        </div>
      )}
      {!done && left > 0 && (
        <div className="chat-note">
          {left === 1 ? 'One answer left. After that, the tutor gives the reason.' : `${left} answers left.`}
        </div>
      )}
    </div>
  )
}
