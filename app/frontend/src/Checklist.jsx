import React from 'react'

const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`

/**
 * The three conditions that unlock "Next task", with their state after the last check.
 * They mirror the Done rule: all tests pass, no model-added line or detail, and every raised decision closed.
 * Before a check, or when the pseudocode changed after one, the state is unknown and every item is grey.
 */
export default function Checklist({ result, stale, openDecisions }) {
  const live = !!result && !stale
  const a = result?.attribution
  const failing = live ? result.tests_total - result.tests_passed : 0
  const added = live ? a.orphans.length + (a.details || []).length : 0
  const items = [
    { goal: 'All tests pass', left: failing, open: plural(failing, 'failing test') },
    { goal: 'No "Model added" code is left', left: added, open: `${plural(added, '"Model added" flag')} left` },
    { goal: 'Every model decision is explained', left: openDecisions, open: `${plural(openDecisions, 'model decision')} to explain` },
  ]
  return (
    <section className="todo">
      <span className="todo-head">Before you can move on:</span>
      {items.map((it) => {
        const state = !live ? 'wait' : it.left ? 'open' : 'ok'
        return (
          <span key={it.goal} className={'todo-item ' + state}>
            <span className="dot">{state === 'ok' ? '✓' : state === 'open' ? '!' : ''}</span>
            {state === 'open' ? it.open : it.goal}
          </span>
        )
      })}
      {!live && <span className="todo-note">{result ? 'Your steps changed. Run Attribute and test again.' : 'Run Attribute and test to see what is left.'}</span>}
    </section>
  )
}
