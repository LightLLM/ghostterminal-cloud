import { useState, useEffect } from 'react'
import { getRules } from '../../api/client'
import type { BusinessRule } from '../../types/api'
import Panel from '../shared/Panel'

export default function SoulScanner() {
  const [rules, setRules] = useState<BusinessRule[]>([])
  const [selected, setSelected] = useState<BusinessRule | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    getRules()
      .then(r => { setRules(r.rules); setLoading(false) })
      .catch(() => { setError('Failed to load rules'); setLoading(false) })
  }, [])

  const statusColor = (s: string) => {
    if (s === 'verified') return 'var(--terminal-green)'
    if (s === 'unverified') return 'var(--warning-amber)'
    return 'var(--text-muted)'
  }

  return (
    <div style={{ display: 'flex', height: '100%', gap: '0' }}>
      {/* Rule list */}
      <div style={{
        width: '320px',
        flexShrink: 0,
        borderRight: '1px solid var(--border-dark)',
        overflowY: 'auto',
        background: 'var(--obsidian-light)',
      }}>
        <div style={{
          padding: '12px 16px',
          borderBottom: '1px solid var(--border-dark)',
          fontSize: '11px',
          letterSpacing: '2px',
          color: 'var(--spectral-violet)',
          textTransform: 'uppercase',
        }}>
          🔍 Soul Scanner — Extracted Rules
        </div>

        {loading && (
          <div style={{ padding: '20px', color: 'var(--text-muted)', fontSize: '12px' }}>
            Scanning legacy source...
          </div>
        )}
        {error && (
          <div style={{ padding: '20px', color: 'var(--failure-red)', fontSize: '12px' }}>
            {error}
          </div>
        )}

        {rules.map(rule => (
          <div
            key={rule.rule_id}
            onClick={() => setSelected(rule)}
            style={{
              display: 'flex',
              gap: '12px',
              alignItems: 'flex-start',
              padding: '12px 16px',
              cursor: 'pointer',
              borderBottom: '1px solid var(--border-dark)',
              background: selected?.rule_id === rule.rule_id
                ? 'var(--obsidian-mid)'
                : 'transparent',
              transition: 'background 0.15s',
            }}
            onMouseEnter={e => {
              if (selected?.rule_id !== rule.rule_id)
                (e.currentTarget as HTMLDivElement).style.background = '#0D1120'
            }}
            onMouseLeave={e => {
              if (selected?.rule_id !== rule.rule_id)
                (e.currentTarget as HTMLDivElement).style.background = 'transparent'
            }}
          >
            <span style={{
              fontFamily: 'Courier New',
              fontSize: '11px',
              color: 'var(--spectral-violet)',
              minWidth: '36px',
            }}>
              {rule.rule_id}
            </span>
            <div style={{ flex: 1 }}>
              <div style={{
                fontSize: '12px',
                color: 'var(--text-primary)',
                lineHeight: 1.4,
              }}>
                {rule.title}
              </div>
              <div style={{
                fontSize: '10px',
                color: statusColor(rule.review_status),
                marginTop: '2px',
                textTransform: 'uppercase',
                letterSpacing: '1px',
              }}>
                ● {rule.review_status}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Rule detail */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '24px', background: 'var(--obsidian)' }}>
        {!selected ? (
          <div style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            height: '100%',
            gap: '12px',
            color: 'var(--text-muted)',
          }}>
            <span style={{ fontSize: '48px' }}>🔍</span>
            <div style={{ fontSize: '14px', fontFamily: 'Courier New' }}>
              Select a business rule to inspect its evidence
            </div>
          </div>
        ) : (
          <div style={{ maxWidth: '720px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {/* Rule header */}
            <div style={{
              borderLeft: '3px solid var(--spectral-violet)',
              paddingLeft: '16px',
            }}>
              <div style={{ fontSize: '11px', color: 'var(--spectral-violet)', letterSpacing: '2px', marginBottom: '4px' }}>
                {selected.rule_id}
              </div>
              <div style={{ fontSize: '20px', color: 'var(--text-primary)', fontFamily: 'Courier New' }}>
                {selected.title}
              </div>
            </div>

            {/* Requirement */}
            <Panel title="Requirement" accent="violet">
              <p style={{ fontFamily: 'Courier New', fontSize: '13px', lineHeight: '1.7', color: 'var(--text-secondary)' }}>
                {selected.requirement}
              </p>
            </Panel>

            {/* Source */}
            <Panel title="Source Traceability" accent="green">
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px', fontFamily: 'Courier New' }}>
                {[
                  ['File', selected.source_file],
                  ['Function', selected.source_function],
                  ['Lines', selected.source_lines],
                  ['Spec', selected.associated_spec],
                ].map(([k, v]) => (
                  <tr key={k} style={{ borderBottom: '1px solid var(--border-dark)' }}>
                    <td style={{ padding: '6px 0', color: 'var(--text-muted)', width: '100px' }}>{k}</td>
                    <td style={{ padding: '6px 0', color: 'var(--terminal-green)' }}>{v}</td>
                  </tr>
                ))}
              </table>
            </Panel>

            {/* Preconditions / Outcomes */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
              <Panel title="Preconditions" accent="cyan">
                <ul style={{ paddingLeft: '16px', fontSize: '12px', color: 'var(--text-secondary)', lineHeight: '1.8', fontFamily: 'Courier New' }}>
                  {selected.preconditions.map((p, i) => <li key={i}>{p}</li>)}
                </ul>
              </Panel>
              <Panel title="State Changes" accent="cyan">
                <ul style={{ paddingLeft: '16px', fontSize: '12px', color: 'var(--text-secondary)', lineHeight: '1.8', fontFamily: 'Courier New' }}>
                  {selected.state_changes.map((s, i) => <li key={i}>{s}</li>)}
                </ul>
              </Panel>
            </div>

            {/* Acceptance criteria */}
            <Panel title="Acceptance Criteria" accent="green">
              <code style={{ fontSize: '12px', color: 'var(--terminal-green)', lineHeight: '1.8', display: 'block', whiteSpace: 'pre-wrap' }}>
                {selected.acceptance_criteria}
              </code>
            </Panel>

            {/* Tests */}
            <Panel title="Associated Tests" accent="violet">
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                {selected.associated_tests.map(t => (
                  <span key={t} style={{
                    background: 'var(--obsidian-mid)',
                    border: '1px solid var(--spectral-violet)',
                    color: 'var(--spectral-violet)',
                    padding: '2px 10px',
                    fontSize: '11px',
                    fontFamily: 'Courier New',
                    borderRadius: '2px',
                  }}>
                    {t}
                  </span>
                ))}
              </div>
            </Panel>

            {/* Review status */}
            <div style={{
              display: 'flex',
              gap: '8px',
              alignItems: 'center',
              fontSize: '11px',
              color: statusColor(selected.review_status),
              fontFamily: 'Courier New',
              letterSpacing: '1px',
              textTransform: 'uppercase',
            }}>
              ● Review status: {selected.review_status}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
