import { useState } from 'react'
import { runVerification } from '../../api/client'
import type { VerificationReport, ScenarioResult } from '../../types/api'
import Panel from '../shared/Panel'

export default function MirrorWorld() {
  const [report, setReport] = useState<VerificationReport | null>(null)
  const [loading, setLoading] = useState(false)
  const [err, setErr] = useState('')
  const [selected, setSelected] = useState<ScenarioResult | null>(null)

  async function run() {
    setLoading(true)
    setErr('')
    setSelected(null)
    try {
      const r = await runVerification()
      setReport(r)
    } catch (e) {
      setErr(String(e))
    } finally {
      setLoading(false)
    }
  }

  const matchColor = (match: boolean) =>
    match ? 'var(--terminal-green)' : 'var(--failure-red)'

  return (
    <div style={{ display: 'flex', height: '100%' }}>
      {/* Left: controls + summary */}
      <div style={{
        width: '340px',
        flexShrink: 0,
        borderRight: '1px solid var(--border-dark)',
        background: 'var(--obsidian-light)',
        display: 'flex',
        flexDirection: 'column',
        padding: '20px',
        gap: '16px',
        overflowY: 'auto',
      }}>
        <div style={{ fontSize: '11px', letterSpacing: '2px', color: 'var(--spectral-violet)', textTransform: 'uppercase' }}>
          🪞 Mirror World — Differential Verification
        </div>

        <p style={{ fontSize: '12px', color: 'var(--text-secondary)', lineHeight: '1.6' }}>
          Runs all 26 scenarios on independent legacy and modern engines.
          Compares outcomes, error categories, quantities, locations, transaction counts and reconciliation totals.
        </p>

        <button
          onClick={run}
          disabled={loading}
          style={{
            background: loading ? 'var(--border-dark)' : 'transparent',
            border: '2px solid var(--spectral-violet)',
            color: 'var(--spectral-violet)',
            fontFamily: 'Courier New',
            fontSize: '13px',
            padding: '12px',
            cursor: loading ? 'not-allowed' : 'pointer',
            letterSpacing: '2px',
            textTransform: 'uppercase',
            borderRadius: '2px',
            transition: 'background 0.2s',
          }}
        >
          {loading ? 'RUNNING VERIFICATION...' : '▶ RUN VERIFICATION'}
        </button>

        {err && <div style={{ color: 'var(--failure-red)', fontSize: '12px' }}>{err}</div>}

        {report && (
          <>
            {/* Summary metrics */}
            <div style={{
              display: 'grid',
              gridTemplateColumns: '1fr 1fr',
              gap: '8px',
            }}>
              {[
                { label: 'TOTAL', val: report.total_scenarios, color: 'var(--text-primary)' },
                { label: 'MATCHED', val: report.matched_scenarios, color: 'var(--terminal-green)' },
                { label: 'DIVERGED', val: report.diverged_scenarios, color: report.diverged_scenarios > 0 ? 'var(--failure-red)' : 'var(--text-muted)' },
                { label: 'MUTATIONS', val: report.active_mutations.length, color: report.active_mutations.length > 0 ? 'var(--warning-amber)' : 'var(--text-muted)' },
              ].map(m => (
                <div key={m.label} style={{
                  background: 'var(--obsidian-mid)',
                  border: '1px solid var(--border-dark)',
                  borderRadius: '2px',
                  padding: '10px',
                  textAlign: 'center',
                }}>
                  <div style={{ fontSize: '24px', color: m.color, fontFamily: 'Courier New' }}>{m.val}</div>
                  <div style={{ fontSize: '9px', color: 'var(--text-muted)', letterSpacing: '1px', marginTop: '2px' }}>{m.label}</div>
                </div>
              ))}
            </div>

            {/* Fingerprints */}
            <div style={{
              background: 'var(--obsidian-mid)',
              border: `1px solid ${report.fingerprints_match ? 'var(--terminal-green)' : 'var(--failure-red)'}`,
              borderRadius: '2px',
              padding: '12px',
              fontSize: '11px',
              fontFamily: 'Courier New',
            }}>
              <div style={{ color: 'var(--text-muted)', marginBottom: '8px', letterSpacing: '1px' }}>
                BEHAVIOURAL FINGERPRINTS
              </div>
              <div style={{ display: 'flex', gap: '8px', alignItems: 'center', marginBottom: '4px' }}>
                <span style={{ color: 'var(--terminal-green)', minWidth: '50px' }}>LEGACY</span>
                <code style={{ color: 'var(--text-secondary)' }}>{report.legacy_fingerprint}</code>
              </div>
              <div style={{ display: 'flex', gap: '8px', alignItems: 'center', marginBottom: '8px' }}>
                <span style={{ color: 'var(--modern-cyan)', minWidth: '50px' }}>MODERN</span>
                <code style={{ color: 'var(--text-secondary)' }}>{report.modern_fingerprint}</code>
              </div>
              <div style={{
                color: matchColor(report.fingerprints_match),
                fontWeight: 'bold',
              }}>
                {report.fingerprints_match ? '✓ FINGERPRINTS MATCH' : '✗ FINGERPRINTS DIFFER'}
              </div>
              <div style={{ color: 'var(--text-muted)', fontSize: '10px', marginTop: '4px' }}>
                Note: Matching fingerprints demonstrate matching serialized results for this scenario suite only. They do not prove universal equivalence.
              </div>
            </div>

            {report.active_mutations.length > 0 && (
              <div style={{
                background: '#1A0E00',
                border: '1px solid var(--warning-amber)',
                borderRadius: '2px',
                padding: '10px',
                fontSize: '12px',
                color: 'var(--warning-amber)',
                fontFamily: 'Courier New',
              }}>
                ⚠ ACTIVE MUTATIONS: {report.active_mutations.join(', ')}
              </div>
            )}
          </>
        )}
      </div>

      {/* Right: scenario list + detail */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        {!report ? (
          <div style={{
            flex: 1,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: 'var(--text-muted)',
            flexDirection: 'column',
            gap: '12px',
          }}>
            <span style={{ fontSize: '48px' }}>🪞</span>
            <span style={{ fontFamily: 'Courier New', fontSize: '14px' }}>
              Run verification to see results
            </span>
          </div>
        ) : (
          <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
            {/* Scenario list */}
            <div style={{
              width: '260px',
              flexShrink: 0,
              overflowY: 'auto',
              borderRight: '1px solid var(--border-dark)',
            }}>
              {report.scenarios.map(s => (
                <div
                  key={s.id}
                  onClick={() => setSelected(s)}
                  style={{
                    padding: '10px 16px',
                    borderBottom: '1px solid var(--border-dark)',
                    cursor: 'pointer',
                    background: selected?.id === s.id ? 'var(--obsidian-mid)' : 'transparent',
                    display: 'flex',
                    gap: '10px',
                    alignItems: 'center',
                    transition: 'background 0.15s',
                  }}
                  onMouseEnter={e => { if (selected?.id !== s.id) (e.currentTarget as HTMLDivElement).style.background = '#0D1120' }}
                  onMouseLeave={e => { if (selected?.id !== s.id) (e.currentTarget as HTMLDivElement).style.background = 'transparent' }}
                >
                  <span style={{ fontSize: '14px' }}>{s.diverged ? '✗' : '✓'}</span>
                  <div>
                    <div style={{ fontSize: '11px', color: 'var(--spectral-violet)', fontFamily: 'Courier New' }}>{s.id}</div>
                    <div style={{ fontSize: '11px', color: 'var(--text-secondary)', lineHeight: '1.4' }}>{s.description}</div>
                  </div>
                </div>
              ))}
            </div>

            {/* Scenario detail */}
            <div style={{ flex: 1, overflowY: 'auto', padding: '20px' }}>
              {!selected ? (
                <div style={{ color: 'var(--text-muted)', fontFamily: 'Courier New', fontSize: '13px' }}>
                  Select a scenario to inspect its results
                </div>
              ) : (
                <div style={{ maxWidth: '640px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
                  <div style={{
                    borderLeft: `3px solid ${selected.diverged ? 'var(--failure-red)' : 'var(--terminal-green)'}`,
                    paddingLeft: '16px',
                  }}>
                    <div style={{ fontSize: '11px', color: 'var(--spectral-violet)', letterSpacing: '1px' }}>{selected.id}</div>
                    <div style={{ fontSize: '18px', color: 'var(--text-primary)', fontFamily: 'Courier New' }}>{selected.description}</div>
                    <div style={{ fontSize: '12px', color: selected.diverged ? 'var(--failure-red)' : 'var(--terminal-green)', marginTop: '4px' }}>
                      {selected.diverged ? '✗ DIVERGED' : '✓ MATCHED'}
                    </div>
                  </div>

                  {/* Operations */}
                  <Panel title="Operation Results" accent={selected.diverged ? 'red' : 'green'}>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      {selected.operations.map((op, i) => (
                        <div key={i} style={{
                          background: op.diverged ? '#1A0505' : 'var(--obsidian-mid)',
                          border: `1px solid ${op.diverged ? 'var(--failure-red)' : 'var(--border-dark)'}`,
                          borderRadius: '2px',
                          padding: '10px 12px',
                          fontSize: '11px',
                          fontFamily: 'Courier New',
                        }}>
                          <code style={{ color: op.diverged ? 'var(--warning-amber)' : 'var(--text-secondary)' }}>
                            {op.command}
                          </code>
                          <div style={{ display: 'flex', gap: '16px', marginTop: '6px' }}>
                            <span style={{ color: 'var(--terminal-green)' }}>
                              Legacy: {op.legacy_accepted ? 'ACCEPTED' : 'REJECTED'}
                              {op.legacy_qty !== null ? ` (qty=${op.legacy_qty})` : ''}
                            </span>
                            <span style={{ color: 'var(--modern-cyan)' }}>
                              Modern: {op.modern_accepted ? 'ACCEPTED' : 'REJECTED'}
                              {op.modern_qty !== null ? ` (qty=${op.modern_qty})` : ''}
                            </span>
                          </div>
                          {op.divergence_reason && (
                            <div style={{ color: 'var(--failure-red)', marginTop: '4px', fontSize: '10px' }}>
                              ⚠ {op.divergence_reason}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </Panel>

                  {/* Counterexample */}
                  {selected.diverged && report.counterexamples.find(cx => cx.scenario_id === selected.id) && (() => {
                    const cx = report.counterexamples.find(cx => cx.scenario_id === selected.id)!
                    return (
                      <Panel title="Counterexample" accent="red">
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', fontSize: '12px', fontFamily: 'Courier New' }}>
                          <div>
                            <span style={{ color: 'var(--text-muted)' }}>Divergent operation: </span>
                            <code style={{ color: 'var(--warning-amber)' }}>{cx.first_divergent_op}</code>
                          </div>
                          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
                            <div style={{ background: '#051A05', border: '1px solid var(--terminal-green)', padding: '8px', borderRadius: '2px' }}>
                              <div style={{ color: 'var(--terminal-green)', fontSize: '10px', marginBottom: '4px' }}>LEGACY</div>
                              <div style={{ color: 'var(--text-secondary)' }}>{cx.legacy_result}</div>
                            </div>
                            <div style={{ background: '#1A0505', border: '1px solid var(--failure-red)', padding: '8px', borderRadius: '2px' }}>
                              <div style={{ color: 'var(--failure-red)', fontSize: '10px', marginBottom: '4px' }}>MODERN</div>
                              <div style={{ color: 'var(--text-secondary)' }}>{cx.modern_result}</div>
                            </div>
                          </div>
                          <div>
                            <span style={{ color: 'var(--text-muted)' }}>Violated rule: </span>
                            <span style={{ color: 'var(--failure-red)' }}>{cx.violated_rule}</span>
                          </div>
                          <div style={{ background: '#1A0A00', border: '1px solid var(--warning-amber)', borderRadius: '2px', padding: '10px' }}>
                            <div style={{ color: 'var(--warning-amber)', fontSize: '10px', marginBottom: '4px' }}>BUSINESS IMPACT</div>
                            <div style={{ color: 'var(--text-secondary)', lineHeight: '1.6' }}>{cx.business_impact}</div>
                          </div>
                          <div>
                            <div style={{ color: 'var(--text-muted)', fontSize: '10px', marginBottom: '6px' }}>REPRODUCTION:</div>
                            {cx.reproduction.map((step, i) => (
                              <div key={i} style={{ color: 'var(--text-secondary)', marginBottom: '2px' }}>{step}</div>
                            ))}
                          </div>
                        </div>
                      </Panel>
                    )
                  })()}

                  {/* Invariant violations */}
                  {selected.invariant_violations.length > 0 && (
                    <Panel title="Invariant Violations" accent="red">
                      {selected.invariant_violations.map((v, i) => (
                        <div key={i} style={{ color: 'var(--failure-red)', fontSize: '12px', fontFamily: 'Courier New', marginBottom: '4px' }}>
                          ⚠ {v}
                        </div>
                      ))}
                    </Panel>
                  )}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
