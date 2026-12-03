import { useEffect, useState } from 'react'
import {
  listMutations,
  activateMutation,
  deactivateMutation,
  clearMutations,
  runVerification,
} from '../../api/client'
import type { MutationSpec, VerificationReport } from '../../types/api'
import Panel from '../shared/Panel'

export default function GhostHunter() {
  const [mutations, setMutations] = useState<MutationSpec[]>([])
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [report, setReport] = useState<VerificationReport | null>(null)
  const [verifying, setVerifying] = useState(false)
  const [loading, setLoading] = useState(false)
  const [err, setErr] = useState('')

  async function refresh() {
    try {
      const { mutations: m } = await listMutations()
      setMutations(m)
    } catch {
      setErr('Failed to load mutations')
    }
  }

  useEffect(() => { refresh() }, [])

  async function toggle(mutation: MutationSpec) {
    setLoading(true)
    try {
      if (mutation.active) {
        await deactivateMutation(mutation.id)
      } else {
        await activateMutation(mutation.id)
      }
      await refresh()
      setReport(null)
    } catch (e) {
      setErr(String(e))
    } finally {
      setLoading(false)
    }
  }

  async function restoreAll() {
    setLoading(true)
    try {
      await clearMutations()
      await refresh()
      setReport(null)
    } finally {
      setLoading(false)
    }
  }

  async function verify() {
    if (!selected) return
    setVerifying(true)
    setReport(null)
    try {
      const r = await runVerification(selected.detected_by_scenarios)
      setReport(r)
    } catch (e) {
      setErr(String(e))
    } finally {
      setVerifying(false)
    }
  }

  // Derive from the latest server state so `active` never goes stale after toggling
  const selected = mutations.find(m => m.id === selectedId) ?? null
  const activeMutations = mutations.filter(m => m.active)
  const detected = report
    ? report.diverged_scenarios > 0
      ? 'DETECTED'
      : 'UNDETECTED'
    : null

  return (
    <div style={{ display: 'flex', height: '100%' }}>
      {/* Mutation list */}
      <div style={{
        width: '300px',
        flexShrink: 0,
        borderRight: '1px solid var(--border-dark)',
        background: 'var(--obsidian-light)',
        display: 'flex',
        flexDirection: 'column',
        overflowY: 'auto',
      }}>
        <div style={{
          padding: '12px 16px',
          borderBottom: '1px solid var(--border-dark)',
          fontSize: '11px',
          letterSpacing: '2px',
          color: 'var(--warning-amber)',
          textTransform: 'uppercase',
        }}>
          🎯 Ghost Hunter — Mutations
        </div>

        {activeMutations.length > 0 && (
          <div style={{
            margin: '12px',
            background: '#1A0A00',
            border: '1px solid var(--warning-amber)',
            borderRadius: '2px',
            padding: '8px 12px',
            fontSize: '11px',
            color: 'var(--warning-amber)',
            fontFamily: 'Courier New',
          }}>
            ⚠ {activeMutations.length} MUTATION{activeMutations.length !== 1 ? 'S' : ''} ACTIVE
          </div>
        )}

        {mutations.map(m => (
          <div
            key={m.id}
            onClick={() => setSelectedId(m.id)}
            style={{
              padding: '12px 16px',
              borderBottom: '1px solid var(--border-dark)',
              cursor: 'pointer',
              background: selected?.id === m.id ? 'var(--obsidian-mid)' : 'transparent',
              transition: 'background 0.15s',
              display: 'flex',
              gap: '10px',
              alignItems: 'flex-start',
            }}
            onMouseEnter={e => { if (selected?.id !== m.id) (e.currentTarget as HTMLDivElement).style.background = '#0D1120' }}
            onMouseLeave={e => { if (selected?.id !== m.id) (e.currentTarget as HTMLDivElement).style.background = 'transparent' }}
          >
            <div style={{
              width: '8px',
              height: '8px',
              borderRadius: '50%',
              background: m.active ? 'var(--warning-amber)' : 'var(--border-mid)',
              marginTop: '4px',
              flexShrink: 0,
              boxShadow: m.active ? '0 0 6px var(--warning-amber)' : 'none',
            }} />
            <div>
              <div style={{ fontSize: '11px', color: 'var(--spectral-violet)', fontFamily: 'Courier New' }}>{m.id}</div>
              <div style={{ fontSize: '12px', color: 'var(--text-secondary)', lineHeight: '1.4' }}>{m.name}</div>
              <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginTop: '2px' }}>
                Rule: {m.affected_rule}
              </div>
            </div>
          </div>
        ))}

        <div style={{ padding: '12px', marginTop: 'auto', borderTop: '1px solid var(--border-dark)' }}>
          <button
            onClick={restoreAll}
            disabled={loading || activeMutations.length === 0}
            style={{
              width: '100%',
              background: 'transparent',
              border: '1px solid var(--border-mid)',
              color: 'var(--text-muted)',
              fontFamily: 'Courier New',
              fontSize: '11px',
              padding: '8px',
              cursor: activeMutations.length === 0 ? 'not-allowed' : 'pointer',
              letterSpacing: '1px',
              borderRadius: '2px',
            }}
          >
            RESTORE ALL (CLEAR MUTATIONS)
          </button>
        </div>
      </div>

      {/* Mutation detail */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        {!selected ? (
          <div style={{
            flex: 1,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '12px',
            color: 'var(--text-muted)',
          }}>
            <span style={{ fontSize: '48px' }}>🎯</span>
            <span style={{ fontFamily: 'Courier New', fontSize: '14px' }}>
              Select a mutation to inspect and activate it
            </span>
          </div>
        ) : (
          <div style={{ maxWidth: '680px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {/* Header */}
            <div style={{
              borderLeft: `3px solid ${selected.active ? 'var(--warning-amber)' : 'var(--border-mid)'}`,
              paddingLeft: '16px',
            }}>
              <div style={{ fontSize: '11px', color: 'var(--spectral-violet)', letterSpacing: '2px' }}>{selected.id}</div>
              <div style={{ fontSize: '20px', color: 'var(--text-primary)', fontFamily: 'Courier New' }}>{selected.name}</div>
              <div style={{
                fontSize: '12px',
                color: selected.active ? 'var(--warning-amber)' : 'var(--text-muted)',
                marginTop: '4px',
              }}>
                {selected.active ? '⚠ MUTATION ACTIVE' : '○ MUTATION INACTIVE'}
              </div>
            </div>

            {/* Description */}
            <Panel title="Description" accent="amber">
              <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: '1.7', fontFamily: 'Courier New' }}>
                {selected.description}
              </p>
            </Panel>

            {/* Behaviour comparison */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
              <Panel title="Expected Behaviour" accent="green">
                <p style={{ fontSize: '12px', color: 'var(--text-secondary)', lineHeight: '1.7', fontFamily: 'Courier New' }}>
                  {selected.expected_behaviour}
                </p>
              </Panel>
              <Panel title="Mutated Behaviour" accent="red">
                <p style={{ fontSize: '12px', color: 'var(--text-secondary)', lineHeight: '1.7', fontFamily: 'Courier New' }}>
                  {selected.mutated_behaviour}
                </p>
              </Panel>
            </div>

            {/* Business consequence */}
            <Panel title="Business Consequence" accent="amber">
              <p style={{ fontSize: '13px', color: 'var(--warning-amber)', lineHeight: '1.7', fontFamily: 'Courier New' }}>
                {selected.business_consequence}
              </p>
            </Panel>

            {/* Affected rule & method */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
              <div style={{
                background: 'var(--obsidian-mid)',
                border: '1px solid var(--border-dark)',
                borderRadius: '2px',
                padding: '10px',
                fontSize: '12px',
                fontFamily: 'Courier New',
              }}>
                <div style={{ color: 'var(--text-muted)', fontSize: '10px', marginBottom: '4px' }}>AFFECTED RULE</div>
                <div style={{ color: 'var(--spectral-violet)' }}>{selected.affected_rule}</div>
              </div>
              <div style={{
                background: 'var(--obsidian-mid)',
                border: '1px solid var(--border-dark)',
                borderRadius: '2px',
                padding: '10px',
                fontSize: '12px',
                fontFamily: 'Courier New',
              }}>
                <div style={{ color: 'var(--text-muted)', fontSize: '10px', marginBottom: '4px' }}>AFFECTED METHOD</div>
                <div style={{ color: 'var(--modern-cyan)' }}>{selected.affected_method}</div>
              </div>
            </div>

            {/* Controls */}
            <div style={{ display: 'flex', gap: '12px' }}>
              <button
                onClick={() => toggle(selected)}
                disabled={loading}
                style={{
                  flex: 1,
                  background: selected.active
                    ? 'transparent'
                    : '#1A0A00',
                  border: `2px solid ${selected.active ? 'var(--terminal-green)' : 'var(--warning-amber)'}`,
                  color: selected.active ? 'var(--terminal-green)' : 'var(--warning-amber)',
                  fontFamily: 'Courier New',
                  fontSize: '13px',
                  padding: '10px',
                  cursor: 'pointer',
                  letterSpacing: '2px',
                  textTransform: 'uppercase',
                  borderRadius: '2px',
                }}
              >
                {selected.active ? '✓ DEACTIVATE MUTATION' : '⚠ ACTIVATE MUTATION'}
              </button>

              <button
                onClick={verify}
                disabled={verifying || !selected.active}
                style={{
                  flex: 1,
                  background: !selected.active ? 'var(--obsidian-mid)' : 'transparent',
                  border: `2px solid ${!selected.active ? 'var(--border-mid)' : 'var(--spectral-violet)'}`,
                  color: !selected.active ? 'var(--text-muted)' : 'var(--spectral-violet)',
                  fontFamily: 'Courier New',
                  fontSize: '13px',
                  padding: '10px',
                  cursor: !selected.active ? 'not-allowed' : 'pointer',
                  letterSpacing: '2px',
                  textTransform: 'uppercase',
                  borderRadius: '2px',
                }}
              >
                {verifying ? 'VERIFYING...' : '▶ VERIFY'}
              </button>
            </div>

            {/* Verification result */}
            {report && detected && (
              <Panel
                title="Verification Result"
                accent={detected === 'DETECTED' ? 'green' : 'red'}
              >
                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', fontSize: '12px', fontFamily: 'Courier New' }}>
                  <div style={{
                    fontSize: '20px',
                    color: detected === 'DETECTED' ? 'var(--terminal-green)' : 'var(--failure-red)',
                    fontWeight: 'bold',
                  }}>
                    {detected === 'DETECTED'
                      ? '✓ MUTATION DETECTED'
                      : '⚠ MUTATION UNDETECTED'}
                  </div>
                  <div style={{ color: 'var(--text-secondary)' }}>
                    {report.matched_scenarios} of {report.total_scenarios} scenarios matched.
                    {report.diverged_scenarios > 0 && ` ${report.diverged_scenarios} diverged.`}
                  </div>

                  {report.counterexamples.map(cx => (
                    <div key={cx.scenario_id} style={{
                      background: '#1A0505',
                      border: '1px solid var(--failure-red)',
                      borderRadius: '2px',
                      padding: '12px',
                    }}>
                      <div style={{ color: 'var(--failure-red)', marginBottom: '6px' }}>
                        Divergence in {cx.scenario_id}: <code>{cx.first_divergent_op}</code>
                      </div>
                      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', marginBottom: '8px' }}>
                        <div>
                          <div style={{ color: 'var(--text-muted)', fontSize: '10px' }}>LEGACY</div>
                          <div style={{ color: 'var(--terminal-green)' }}>{cx.legacy_result}</div>
                        </div>
                        <div>
                          <div style={{ color: 'var(--text-muted)', fontSize: '10px' }}>MODERN (MUTATED)</div>
                          <div style={{ color: 'var(--failure-red)' }}>{cx.modern_result}</div>
                        </div>
                      </div>
                      <div style={{ color: 'var(--warning-amber)', fontSize: '11px' }}>
                        {cx.business_impact}
                      </div>
                    </div>
                  ))}
                </div>
              </Panel>
            )}

            {err && <div style={{ color: 'var(--failure-red)', fontSize: '12px', fontFamily: 'Courier New' }}>{err}</div>}
          </div>
        )}
      </div>
    </div>
  )
}
