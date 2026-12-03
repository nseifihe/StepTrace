import React, { useMemo, useState } from 'react'
import { highlightLine } from './highlight.jsx'

/** Flagged parts (model-added details) of the statement that starts on line n. */
const flaggedParts = (s, n) => (s && s.lineno === n && s.parts ? s.parts.filter((p) => !p.asked) : [])

/** Token colouring with each flagged span wrapped in an amber mark. Spans come from the AST, so they never split a token. */
function renderCode(text, parts) {
  if (!parts.length) return highlightLine(text)
  const out = []
  let pos = 0
  for (const p of [...parts].sort((a, b) => a.col - b.col)) {
    if (p.col < pos) continue // nested inside a span already marked
    if (p.col > pos) out.push(<React.Fragment key={'t' + pos}>{highlightLine(text.slice(pos, p.col))}</React.Fragment>)
    out.push(<mark key={'m' + p.col} className="detail">{highlightLine(text.slice(p.col, p.end_col))}</mark>)
    pos = p.end_col
  }
  if (pos < text.length) out.push(<React.Fragment key={'t' + pos}>{highlightLine(text.slice(pos))}</React.Fragment>)
  return out
}

/**
 * Read-only Python with attribution overlays.
 * `attribution` (from the last check) gives one unit per non-blank line with the chunks it implements
 * (`chunks`, `steps`; `step` is "task" for the def line, else the first step or null).
 * Consecutive unlinked lines are grouped into one amber block. Hovering a line highlights its source steps and chunks.
 * A linked statement's `parts` with asked=false are model-added details, marked inside the line by column span.
 * `decisionMarks` (line number -> key decision) marks linked lines whose content the model decided, because the
 * step behind them is vague. `focusLines` are the lines of the decision card under the pointer.
 */
export default function PythonView({ code, attribution, stale, hoveredSteps, onHoverStatement, decisionMarks, focusLines, error }) {
  const [hoverLine, setHoverLine] = useState(null)
  const lines = (code || '').replace(/\n$/, '').split('\n')

  // line number -> statement (innermost statement that starts on this line; else the enclosing compound).
  const byLine = useMemo(() => {
    const map = new Map()
    if (!attribution) return map
    for (const s of attribution.statements) {
      for (let l = s.lineno; l <= s.end_lineno; l++) if (!map.has(l)) map.set(l, s)
    }
    // Lines not starting a statement (e.g. `else:`) inherit the next statement's attribution.
    for (let l = 1; l <= lines.length; l++) {
      if (!map.has(l)) {
        const next = [...map.keys()].filter((k) => k > l).sort((a, b) => a - b)[0]
        if (next) map.set(l, map.get(next))
      }
    }
    return map
  }, [attribution, code])

  const chunkText = (id) => attribution?.chunks?.find((c) => c.id === id)?.text
  const isLinkedTo = (s) => !!s && Array.isArray(s.steps) && s.steps.some((n) => (hoveredSteps || []).includes(n))

  if (error) return <div className="editor py"><div className="row"><span className="ln"> </span><span className="code error">{error}</span></div></div>
  if (!code) return <div className="editor py"><div className="placeholder">Python appears here as you write steps.</div></div>

  // Group consecutive lines into blocks: amber when the statement is unattributed.
  const blocks = []
  lines.forEach((text, i) => {
    const n = i + 1
    const s = byLine.get(n)
    const orphan = !!s && s.step !== 'task' && !(s.chunks && s.chunks.length) && !stale
    const last = blocks[blocks.length - 1]
    if (orphan && last && last.orphan) last.rows.push({ n, text, s })
    else if (!orphan && last && !last.orphan) last.rows.push({ n, text, s })
    else blocks.push({ orphan, sid: s?.id, rows: [{ n, text, s }] })
  })

  const markOf = (n) => (!stale && decisionMarks ? decisionMarks.get(n) : null)
  const hovered = hoverLine ? byLine.get(hoverLine) : null
  const hoveredDetails = flaggedParts(hovered, hoverLine)
  const hoveredMark = hoverLine ? markOf(hoverLine) : null
  const tip = hovered && !stale ? (
    hovered.step === 'task' ? { cls: 'amber', t1: 'From the task', t2: 'The function signature comes from the task, not from a step.' }
    : !(hovered.chunks && hovered.chunks.length) ? { cls: 'amber', t1: 'Model added', t2: hovered.reason || 'No pseudocode step asks for this line.' }
    : hoveredMark ? { cls: 'purple', t1: `From step ${hovered.steps.join(', ')}, but the model decided`, t2: hoveredMark.message || hoveredMark.decision }
    : hoveredDetails.length ? { cls: 'amber', t1: `From step ${hovered.steps.join(', ')}, with a model-added detail`,
        t2: hoveredDetails.map((p) => `${p.text} — ${p.reason || 'No step asks for this operation.'}`).join('\n') }
    : { cls: '', t1: `From step ${hovered.steps.join(', ')}`, t2: hovered.chunks.map((id) => `${id}: ${chunkText(id) || ''}`).join('\n') }
  ) : null

  const enter = (n, s) => { setHoverLine(n); onHoverStatement && onHoverStatement(s && s.chunks && s.chunks.length ? s : null) }
  const leave = () => { setHoverLine(null); onHoverStatement && onHoverStatement(null) }

  const rowCls = (n, s) => {
    const c = ['row', 'clickable']
    if (markOf(n)) c.push('decided')
    if (!stale && focusLines && focusLines.includes(n)) c.push('focus')
    if (hoverLine === n) c.push('hover')
    else if (!stale && isLinkedTo(s)) c.push('linked')
    return c.join(' ')
  }

  return (
    <div className={'editor py' + (stale ? ' stale' : '')}>
      {blocks.map((b, bi) => b.orphan ? (
        <div key={bi} className={'amber-block' + (b.rows.some((r) => r.n === hoverLine) ? ' hover' : '')}>
          {b.rows.map(({ n, text, s }) => (
            <div key={n} className={rowCls(n, s)} onMouseEnter={() => enter(n, s)} onMouseLeave={leave}>
              <span className="ln">{n}</span><span className="code">{highlightLine(text)}</span>
            </div>
          ))}
          <span className="tag-model">Model added</span>
        </div>
      ) : b.rows.map(({ n, text, s }) => {
        const details = stale ? [] : flaggedParts(s, n)
        return (
          <div key={n} className={rowCls(n, s)} onMouseEnter={() => enter(n, s)} onMouseLeave={leave}>
            <span className="ln">{n}</span><span className="code">{renderCode(text, details)}</span>
            {markOf(n)
              ? <span className="tag-model decided">Model decided</span>
              : details.length > 0 && <span className="tag-model">Model added detail</span>}
          </div>
        )
      }))}
      {tip && <div className={'tooltip ' + tip.cls}><div className="t1">{tip.t1}</div><div className="t2">{tip.t2}</div></div>}
    </div>
  )
}
