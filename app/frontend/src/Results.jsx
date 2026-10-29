import React from 'react'

const fmt = (v) => JSON.stringify(v)

export default function Results({ result, stale, onHoverStatement, onHoverStep }) {
  if (!result) return null
  const { tests, tests_passed, tests_total, attribution: a, done } = result
  const allPass = tests_passed === tests_total
  const failing = tests.filter((t) => !t.passed)
  const orphanStmts = a.statements.filter((s) => a.orphans.includes(s.id))
  const deadSteps = a.steps.filter((s) => a.dead_steps.includes(s.n))
  const details = a.details || []

  return (
    <section className={'results' + (stale ? ' stale' : '')}>
      <div className="strip">
        <div className="sec"><span className="label">Tests</span></div>
        <div className="sec">
          <span className={'pass' + (allPass ? '' : ' fail')}>
            <span className={'check' + (allPass ? '' : ' fail')}>
              {allPass
                ? <svg width="14" height="14" viewBox="0 0 20 20"><path d="M4 10.5 L8.2 14.5 L16 6" fill="none" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round"/></svg>
                : <svg width="14" height="14" viewBox="0 0 20 20"><path d="M5 5 L15 15 M15 5 L5 15" fill="none" stroke="#fff" strokeWidth="2.6" strokeLinecap="round"/></svg>}
            </span>
            {tests_passed} / {tests_total} passed
          </span>
        </div>
        <div className="sec" style={{ marginLeft: 16 }}><span className="label">Attribution</span></div>
        <div className="sec"><span className="stat"><b>{a.statements_linked} of {a.statements_total}</b> statements linked</span></div>
        <div className="sec"><span className="stat"><b>{a.steps_linked} of {a.steps_total}</b> steps linked</span></div>
        {stale
          ? <div className="status-pill stale">Pseudocode changed. Run Attribute and test again.</div>
          : done
            ? <div className="status-pill done">✓ Done: tests pass and every statement and detail is yours</div>
            : <div className="status-pill"><span className="bang">!</span>Needs revision</div>}
      </div>

      {failing.length > 0 && (
        <div className="notice red">
          <span className="bang">!</span>
          <div>
            <div className="h">{failing.length} failing test{failing.length > 1 ? 's' : ''}</div>
            <ul>
              {failing.map((t) => (
                <li key={t.index}>
                  <code>{result.task_function}({t.args.map(fmt).join(', ')})</code> expected <code>{fmt(t.expected)}</code>,
                  {t.error ? <> raised <code>{t.error}</code></> : <> got <code>{fmt(t.got)}</code></>}
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {orphanStmts.length > 0 && (
        <div className="notice">
          <span className="bang">!</span>
          <div>
            <div className="h">{orphanStmts.length} model-added statement{orphanStmts.length > 1 ? 's' : ''}</div>
            <div className="d">The model wrote these lines without a step that asks for them. If the task needs them, add the missing step to your pseudocode.</div>
            <ul>
              {orphanStmts.map((s) => (
                <li key={s.id} className="hoverable" onMouseEnter={() => onHoverStatement(s)} onMouseLeave={() => onHoverStatement(null)}>
                  Line {s.lineno}: <code>{s.text}</code>{s.reason && s.reason !== 'mock attribution' ? ` — ${s.reason}` : ''}
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {details.length > 0 && (
        <div className="notice">
          <span className="bang">!</span>
          <div>
            <div className="h">{details.length} model-added detail{details.length > 1 ? 's' : ''}</div>
            <div className="d">These operations sit inside lines your steps asked for, but no step mentions them. If the task needs them, say so in the step.</div>
            <ul>
              {details.map((d, i) => (
                <li key={i} className="hoverable" onMouseEnter={() => onHoverStep(d.step)} onMouseLeave={() => onHoverStep(null)}>
                  Line {d.lineno}: <code>{d.text}</code> in a step {d.step} line{d.reason ? ` — ${d.reason}` : ''}
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {deadSteps.length > 0 && (
        <div className="notice">
          <span className="bang">!</span>
          <div>
            <div className="h">{deadSteps.length} step{deadSteps.length > 1 ? 's' : ''} produced no code</div>
            <div className="d">The model did not act on these steps. They may be redundant, or too vague to translate.</div>
            <ul>
              {deadSteps.map((s) => (
                <li key={s.n} className="hoverable" onMouseEnter={() => onHoverStep(s.n)} onMouseLeave={() => onHoverStep(null)}>
                  Step {s.n}: <code>{s.text.trim()}</code>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </section>
  )
}
