import React, { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api.js'
import PseudocodeEditor from './PseudocodeEditor.jsx'
import PythonView from './PythonView.jsx'
import Results from './Results.jsx'
import Decisions from './Decisions.jsx'
import Legend from './Legend.jsx'
import Checklist from './Checklist.jsx'

const DEBOUNCE_MS = 1500

export default function App() {
  const [health, setHealth] = useState(null)
  const [taskList, setTaskList] = useState([])
  const [task, setTask] = useState(null)
  const [pseudocode, setPseudocode] = useState('')
  const [code, setCode] = useState('')
  const [translating, setTranslating] = useState(false)
  const [translateError, setTranslateError] = useState(null)
  const [checking, setChecking] = useState(false)
  const [result, setResult] = useState(null)        // last Attribute-and-test result
  const [checkedVersion, setCheckedVersion] = useState(null) // pseudocode+code the result refers to
  const [error, setError] = useState(null)
  const [hoveredStep, setHoveredStep] = useState(null)   // step hovered in pseudocode or results
  const [hoveredStmt, setHoveredStmt] = useState(null)   // hovered Python line (its steps and chunks)
  // Key decisions the model made (check status "vague" or "missing"). Once raised, a decision stays until the learner
  // explains why it is necessary: the check shows what the model chose, so a later pseudocode edit proves nothing.
  // After the last failed answer the tutor gives the reason, and the decision closes as 'revealed'.
  const [flagged, setFlagged] = useState({})             // decision id -> decision, as last raised
  const [closed, setClosed] = useState({})               // decision id -> 'explained' (tutor accepted) or 'revealed' (tutor gave the reason)
  const [chats, setChats] = useState({})                 // decision id -> { messages, busy, error, attemptsLeft }
  const [hoveredDecision, setHoveredDecision] = useState(null)
  const taskId = useRef(null)
  const timer = useRef(null)
  const latestReq = useRef(0)
  const cache = useRef(new Map())

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth({ provider: 'offline' }))
    api.tasks().then((list) => { setTaskList(list); if (list.length) selectTask(list[0].id) }).catch((e) => setError(e.message))
  }, [])

  const selectTask = async (id) => {
    setError(null); setResult(null); setCheckedVersion(null); setCode(''); setPseudocode(''); setTranslateError(null)
    setFlagged({}); setClosed({}); setChats({}); setHoveredDecision(null)
    taskId.current = id
    cache.current.clear()
    try { setTask(await api.task(id)) } catch (e) { setError(e.message) }
  }

  const runTranslate = useCallback(async (text) => {
    if (!task) return
    if (!text.trim()) { setCode(''); setTranslating(false); return }
    const key = task.id + '\n' + text
    if (cache.current.has(key)) { setCode(cache.current.get(key)); setTranslating(false); return }
    const id = ++latestReq.current
    setTranslating(true); setTranslateError(null)
    try {
      const r = await api.translate(task.id, text)
      if (id !== latestReq.current) return
      cache.current.set(key, r.code)
      setCode(r.code)
      if (!r.syntax_ok) setTranslateError('The model returned code that does not parse. Try rewording the last step.')
    } catch (e) {
      if (id === latestReq.current) setTranslateError(e.message)
    } finally {
      if (id === latestReq.current) setTranslating(false)
    }
  }, [task])

  const onPseudocodeChange = (text) => {
    setPseudocode(text)
    clearTimeout(timer.current)
    timer.current = setTimeout(() => runTranslate(text), DEBOUNCE_MS)
  }

  const attributeAndTest = async () => {
    if (!task || !code) return
    clearTimeout(timer.current)
    setChecking(true); setError(null)
    try {
      // Make sure the code matches the current pseudocode before checking.
      let current = code
      const key = task.id + '\n' + pseudocode
      if (!cache.current.has(key) || cache.current.get(key) !== code) {
        const r = await api.translate(task.id, pseudocode)
        cache.current.set(key, r.code); current = r.code; setCode(r.code)
      }
      const r = await api.check(task.id, pseudocode, current)
      r.task_function = task.function_name
      r.tests = r.tests.map((t, i) => ({ ...t, args: task.tests[i].args }))
      setResult(r)
      setCheckedVersion({ pseudocode, code: current })
      const raised = (r.decisions || []).filter((d) => d.status === 'vague' || d.status === 'missing')
      if (raised.length) setFlagged((f) => ({ ...f, ...Object.fromEntries(raised.map((d) => [d.id, d])) }))
    } catch (e) {
      setError(e.message)
    } finally {
      setChecking(false)
    }
  }

  // Send the learner's explanation of one decision to the tutor. Resolves to false when the request failed.
  const sendExplanation = async (id, text) => {
    if (!task) return false
    const forTask = task.id
    const before = chats[id]?.messages || []
    const left = chats[id]?.attemptsLeft
    const messages = [...before, { role: 'learner', text }]
    setChats((c) => ({ ...c, [id]: { messages, busy: true, error: null, attemptsLeft: left } }))
    try {
      const v = checkedVersion || { pseudocode, code }
      const r = await api.explain(forTask, id, v.pseudocode, v.code, messages.map((m) => ({ role: m.role, text: m.text })))
      if (taskId.current !== forTask) return false
      // The tutor either accepts, gives a hint, or (after the last failed answer) gives the reason itself.
      const reply = { role: 'tutor', text: r.reply, accepted: r.accepted, revealed: !!r.revealed }
      setChats((c) => ({ ...c, [id]: { messages: [...messages, reply], busy: false, error: null, attemptsLeft: r.attempts_left } }))
      if (r.accepted || r.revealed) setClosed((s) => ({ ...s, [id]: r.accepted ? 'explained' : 'revealed' }))
      return true
    } catch (e) {
      if (taskId.current === forTask) setChats((c) => ({ ...c, [id]: { messages: before, busy: false, error: e.message, attemptsLeft: left } }))
      return false
    }
  }

  const stale = !!result && !!checkedVersion && (checkedVersion.pseudocode !== pseudocode || checkedVersion.code !== code)
  const attribution = result && !stale ? result.attribution : null
  const decisionItems = Object.values(flagged)
  const openDecisions = decisionItems.filter((d) => !closed[d.id]).length
  const done = !!result && (result.base_done ?? result.done) && openDecisions === 0
  // Lines and steps come from the current check only; a decision raised by an earlier check has no place in this code.
  const currentDecisions = attribution ? (result.decisions || []) : []
  const decisionMarks = new Map()
  for (const d of currentDecisions) if (d.status === 'vague' && !closed[d.id]) d.lines.forEach((l) => decisionMarks.set(l, d))
  const focused = hoveredDecision ? currentDecisions.find((d) => d.id === hoveredDecision.id) : null
  // The next task unlocks when nothing is left to do here: the check is current, it passed, and every decision is closed.
  const taskIndex = task ? taskList.findIndex((t) => t.id === task.id) : -1
  const nextTask = taskIndex >= 0 ? taskList[taskIndex + 1] : null
  const finished = done && !stale
  const onHoverDecision = (d) => {
    setHoveredDecision(d)
    setHoveredStep((d && currentDecisions.find((c) => c.id === d.id)?.step) || null)
  }
  const liveSteps = hoveredStmt ? hoveredStmt.steps : hoveredStep ? [hoveredStep] : []
  const liveChunks = hoveredStmt && attribution ? attribution.chunks.filter((c) => hoveredStmt.chunks.includes(c.id)) : []
  const deadChunks = attribution ? attribution.chunks.filter((c) => !c.linked) : []

  return (
    <>
      <header className="topbar">
        <div className="logo">
          <svg viewBox="0 0 36 36" fill="none" stroke="#2563eb" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
            <circle cx="8" cy="18" r="3.5" fill="#2563eb"/><circle cx="28" cy="8" r="3.5" fill="#2563eb"/><circle cx="28" cy="28" r="3.5" fill="#2563eb"/>
            <path d="M11 16 L25 9.5 M11 20 L25 26.5 M28 11.5 L28 24.5"/>
          </svg>
          <span className="brand">StepTrace</span>
        </div>
        <div className="vdiv"></div>
        <div className="workspace">Algorithm workspace</div>
        <div className="spacer"></div>
        {health && <span className={'provider' + (health.provider === 'mock' ? ' mock' : '')}>
          {health.provider === 'mock' ? 'Mock model (no LLM)' : health.provider === 'offline' ? 'Backend offline' : `${health.provider} · ${health.model}`}
        </span>}
      </header>

      <section className="taskrow">
        <select className="task-select" value={task?.id || ''} onChange={(e) => selectTask(e.target.value)}>
          {taskList.map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}
        </select>
        <div className="vdiv"></div>
        <div className="task-desc">{task?.description}</div>
        {task && <span className="task-sig">def {task.signature}</span>}
        <button className="btn-primary" onClick={attributeAndTest} disabled={!code || checking || translating}>
          {checking ? 'Checking…' : 'Attribute and test'}
        </button>
        <button className="btn-next" onClick={() => nextTask && selectTask(nextTask.id)} disabled={!finished || !nextTask}
          title={finished ? (nextTask ? `Go to: ${nextTask.title}` : 'This was the last task.') : 'Finish this task first: pass the tests and close every flag.'}>
          {nextTask ? 'Next task →' : finished ? 'All tasks done' : 'Last task'}
        </button>
      </section>
      {task && (
        <div className="examples">
          {task.examples.map((e, i) => (
            <span key={i} className="example">{task.function_name}({e.args.map((a) => JSON.stringify(a)).join(', ')}) → {JSON.stringify(e.expected)}</span>
          ))}
        </div>
      )}

      {error && <div className="error-banner">{error}</div>}

      <section className="editors">
        <div className="panel">
          <div className="panel-head">
            <span className="panel-title">Your pseudocode</span>
            <span className="badge">Editable</span>
            <span className="spacer"></span>
            <button className="btn-ghost" onClick={() => onPseudocodeChange('')} disabled={!pseudocode}>Clear</button>
          </div>
          <PseudocodeEditor
            value={pseudocode}
            onChange={onPseudocodeChange}
            linkedSteps={liveSteps}
            linkedChunks={liveChunks}
            deadSteps={attribution ? attribution.dead_steps : []}
            deadChunks={deadChunks}
            onHoverStep={setHoveredStep}
          />
        </div>
        <div className="panel">
          <div className="panel-head">
            <span className="panel-title">Generated Python</span>
            <span className="badge">Python 3</span>
            {translateError
              ? <span className="badge error">Translation failed</span>
              : <span className={'badge live' + (translating ? ' busy' : '')}>{translating ? 'Translating…' : 'Live translation'}</span>}
          </div>
          <PythonView
            code={code}
            attribution={attribution}
            stale={stale}
            hoveredSteps={liveSteps}
            onHoverStatement={setHoveredStmt}
            decisionMarks={decisionMarks}
            focusLines={focused ? focused.lines : []}
            error={translateError && !code ? translateError : null}
          />
        </div>
      </section>

      <Checklist result={result} stale={stale} openDecisions={openDecisions} />
      <Legend />

      <Results
        result={result}
        stale={stale}
        done={done}
        openDecisions={openDecisions}
        onHoverStatement={setHoveredStmt}
        onHoverStep={setHoveredStep}
      />

      <Decisions
        items={decisionItems}
        closed={closed}
        chats={chats}
        onSend={sendExplanation}
        onHover={onHoverDecision}
      />

      <footer className="footer">
        <span className="info">i</span>
        <span>Python updates when you pause typing. Select <b>Attribute and test</b> when ready. Results belong to the version you checked; edit the pseudocode and check again.</span>
      </footer>
    </>
  )
}
