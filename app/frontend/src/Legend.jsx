import React from 'react'

/**
 * What each mark in the two panels means. Each entry shows the mark in its own colours.
 * `must` is what the learner has to do before the task counts as done; `free` marks a flag that does not block.
 */
const ITEMS = [
  { cls: 'linked', label: 'Linked', text: 'Hover a line. Blue shows the step that asked for a code line, or the code that a step produced.', free: 'Nothing to do.' },
  { cls: 'decided', label: 'Model decided', text: 'A step asks for this line, but does not say what goes in it. The model chose the content.', must: 'Explain why in its card below.' },
  { cls: 'added', label: 'Model added', text: 'No step asks for this code. The model wrote it on its own.', must: 'Write a step that asks for it. If it has a card below, explain why there too.' },
  { cls: 'added', label: 'Model added detail', text: 'A step asks for this line, but not for the marked part of it.', must: 'Say that part in the step.' },
  { cls: 'added', label: 'No code', text: 'In your pseudocode: this step or phrase produced no code.', free: 'It does not stop you.' },
]

export default function Legend() {
  return (
    <details className="legend" open>
      <summary>What the flags mean</summary>
      <div className="legend-items">
        {ITEMS.map((it) => (
          <div key={it.label} className="legend-item">
            <span className={'legend-tag ' + it.cls}>{it.label}</span>
            <span>
              {it.text}{' '}
              {it.must ? <><b className="must">Required:</b> {it.must}</> : <><b className="free">Not required.</b> {it.free}</>}
            </span>
          </div>
        ))}
      </div>
    </details>
  )
}
