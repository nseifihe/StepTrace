async function request(path, options) {
  const r = await fetch(path, options)
  if (!r.ok) {
    let detail = r.statusText
    try { detail = (await r.json()).detail || detail } catch {}
    throw new Error(detail)
  }
  return r.json()
}

const post = (path, body) =>
  request(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })

export const api = {
  health: () => request('/api/health'),
  tasks: () => request('/api/tasks'),
  task: (id) => request(`/api/tasks/${id}`),
  translate: (task_id, pseudocode) => post('/api/translate', { task_id, pseudocode }),
  check: (task_id, pseudocode, code) => post('/api/check', { task_id, pseudocode, code }),
  explain: (task_id, decision_id, pseudocode, code, messages) =>
    post('/api/explain', { task_id, decision_id, pseudocode, code, messages }),
}
