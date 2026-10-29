import React from 'react'

const KW = new Set(['def','return','for','in','if','elif','else','while','and','or','not','is','None','True','False','break','continue','pass','import','from','as','with','try','except','finally','raise','lambda','yield','del','global','nonlocal','assert','class'])
const TOKEN = /("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|#.*$|\b\d+(?:\.\d+)?\b|\b[A-Za-z_]\w*\b|\s+|.)/gm

/** Minimal Python token colouring for one line. */
export function highlightLine(line) {
  const out = []
  let i = 0
  for (const m of line.matchAll(TOKEN)) {
    const t = m[0]
    let cls = null
    if (t[0] === '"' || t[0] === "'") cls = 'str'
    else if (t[0] === '#') cls = 'cm'
    else if (/^\d/.test(t)) cls = 'num'
    else if (KW.has(t)) cls = 'kw'
    out.push(cls ? <span key={i} className={cls}>{t}</span> : t)
    i++
  }
  return out
}
