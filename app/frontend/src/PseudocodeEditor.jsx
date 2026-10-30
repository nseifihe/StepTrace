import React, { useRef } from 'react'

/**
 * Plain textarea with a line-number gutter and a mirror layer behind it.
 * The mirror paints per-row highlights: linked (steps of the hovered Python line) and dead (steps whose
 * chunks all produced no code at the last check). Inside a row it marks chunk phrases: the chunks the
 * hovered Python line implements (blue) and chunks that produced no code (amber).
 */
export default function PseudocodeEditor({ value, onChange, linkedSteps, linkedChunks, deadSteps, deadChunks, onHoverStep, disabled }) {
  const ta = useRef(null)
  const mirror = useRef(null)
  const lines = value.split('\n')
  const linked = new Set(linkedSteps || [])
  const dead = new Set(deadSteps || [])

  // step number -> [{spans, cls}] for the phrase marks of that row.
  const marks = new Map()
  const add = (chunk, cls) => {
    for (const [a, b] of chunk.spans || []) {
      if (!marks.has(chunk.step)) marks.set(chunk.step, [])
      marks.get(chunk.step).push({ a, b, cls })
    }
  }
  for (const c of deadChunks || []) add(c, 'chunk-dead')
  for (const c of linkedChunks || []) add(c, 'chunk-linked')

  const renderLine = (line, n) => {
    const spans = (marks.get(n) || []).sort((x, y) => x.a - y.a)
    if (!spans.length) return line || ' '
    const out = []
    let pos = 0
    for (const sp of spans) {
      if (sp.a < pos) continue
      if (sp.a > pos) out.push(line.slice(pos, sp.a))
      out.push(<mark key={sp.a} className={sp.cls}>{line.slice(sp.a, sp.b)}</mark>)
      pos = sp.b
    }
    if (pos < line.length) out.push(line.slice(pos))
    return out
  }

  const syncScroll = () => {
    if (mirror.current && ta.current) {
      mirror.current.scrollTop = ta.current.scrollTop
      mirror.current.scrollLeft = ta.current.scrollLeft
    }
  }

  const onKeyDown = (e) => {
    if (e.key === 'Tab') {
      e.preventDefault()
      const el = e.target
      const s = el.selectionStart, end = el.selectionEnd
      const next = value.slice(0, s) + '    ' + value.slice(end)
      onChange(next)
      requestAnimationFrame(() => { el.selectionStart = el.selectionEnd = s + 4 })
    }
  }

  return (
    <div className="pseudo">
      <div className="gutter" />
      <div className="mirror" ref={mirror} style={{ overflow: 'hidden' }}>
        {lines.map((line, i) => {
          const n = i + 1
          const cls = ['row', linked.has(n) ? 'linked' : '', dead.has(n) ? 'dead' : ''].join(' ')
          return (
            <div key={i} className={cls}
                 onMouseEnter={() => onHoverStep && onHoverStep(n)}
                 onMouseLeave={() => onHoverStep && onHoverStep(null)}>
              <span className="ln">{n}</span>
              <span className="code">{renderLine(line, n)}</span>
              {dead.has(n) && <span className="tag-dead">No code</span>}
            </div>
          )
        })}
      </div>
      <textarea
        ref={ta}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onScroll={syncScroll}
        onKeyDown={onKeyDown}
        spellCheck={false}
        disabled={disabled}
        placeholder={'Write one step per line in plain language.\nIndent the body of a loop or a branch.\n\nExample:\n  set total to 0\n  for each number in the list\n      if the number is greater than 0, add it to total\n  return total'}
      />
    </div>
  )
}
