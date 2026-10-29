import React, { useRef } from 'react'

/**
 * Plain textarea with a line-number gutter and a mirror layer behind it.
 * The mirror paints per-row highlights: linked (hovered Python statement's source step)
 * and dead (step that produced no code at the last check).
 */
export default function PseudocodeEditor({ value, onChange, linkedStep, deadSteps, onHoverStep, disabled }) {
  const ta = useRef(null)
  const mirror = useRef(null)
  const lines = value.split('\n')
  const dead = new Set(deadSteps || [])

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
          const cls = ['row', linkedStep === n ? 'linked' : '', dead.has(n) ? 'dead' : ''].join(' ')
          return (
            <div key={i} className={cls}
                 onMouseEnter={() => onHoverStep && onHoverStep(n)}
                 onMouseLeave={() => onHoverStep && onHoverStep(null)}>
              <span className="ln">{n}</span>
              <span className="code">{line || ' '}</span>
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
