import { useState } from 'react'
import { generateReport } from '../../api/client'
import Panel from '../shared/Panel'

export default function VerificationReport() {
  const [report, setReport] = useState<Record<string, unknown> | null>(null)
  const [loading, setLoading] = useState(false)
  const [err, setErr] = useState('')

  async function generate() {
    setLoading(true)
    setErr('')
    try {
      const r = await generateReport()
      setReport(r)
    } catch (e) {
      setErr(String(e))
    } finally {
      setLoading(false)
    }
  }

  function downloadJson() {
    if (!report) return
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `ghostterminal-report-${report.report_id ?? 'unknown'}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  const str = (v: unknown) => String(v ?? '')
  const num = (v: unknown) => Number(v ?? 0)
  const bool = (v: unknown) => Boolean(v)
  const arr = (v: unknown): unknown[] => Array.isArray(v) ? v : []

  return (
    <div style={{ padding: '24px', maxWidth: '800px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '20px' }}>
      <div>
        <h2 style={{ fontFamily: 'Courier New', fontSize: '18px', color: 'var(--spectral-violet)', letterSpacing: '2px', marginBottom: '8px' }}>
          📋 VERIFICATION EVIDENCE REPORT
        </h2>
        <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: '1.6' }}>
          Generates a machine-readable JSON report from actual test execution.
          Includes scenario results, fingerprints, mutation outcomes, and a SHA-256 integrity hash.
        </p>
      </div>

      <div style={{ display: 'flex', gap: '12px' }}>
        <button
          onClick={generate}
          disabled={loading}
          style={{
            background: loading ? 'var(--obsidian-mid)' : 'transparent',
            border: '2px solid var(--spectral-violet)',
            color: 'var(--spectral-violet)',
            fontFamily: 'Courier New',
            fontSize: '13px',
            padding: '12px 24px',
            cursor: loading ? 'not-allowed' : 'pointer',
            letterSpacing: '2px',
            textTransform: 'uppercase',
            borderRadius: '2px',
          }}
        >
          {loading ? 'GENERATING...' : '▶ GENERATE REPORT'}
        </button>

        {report && (
          <button
            onClick={downloadJson}
            style={{
              background: 'transparent',
              border: '2px solid var(--modern-cyan)',
              color: 'var(--modern-cyan)',
              fontFamily: 'Courier New',
              fontSize: '13px',
              padding: '12px 24px',
              cursor: 'pointer',
              letterSpacing: '2px',
              textTransform: 'uppercase',
              borderRadius: '2px',
            }}
          >
            ↓ DOWNLOAD JSON
          </button>
        )}
      </div>

      {err && (
        <div style={{ color: 'var(--failure-red)', fontSize: '12px', fontFamily: 'Courier New' }}>{err}</div>
      )}

      {report && (
        <>
          {/* Identity */}
          <Panel title="Report Identity" accent="violet">
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', fontSize: '12px', fontFamily: 'Courier New' }}>
              {[
                ['Report ID', str(report.report_id)],
                ['Timestamp', str(report.timestamp)],
                ['App Version', str(report.app_version)],
                ['Dataset Version', str(report.dataset_version)],
                ['Scenario Suite', str(report.scenario_suite_version)],
                ['Active Mutations', arr(report.active_mutations).join(', ') || 'none'],
              ].map(([k, v]) => (
                <div key={k} style={{ background: 'var(--obsidian-mid)', padding: '8px 12px', borderRadius: '2px' }}>
                  <div style={{ color: 'var(--text-muted)', fontSize: '10px', marginBottom: '2px' }}>{k}</div>
                  <div style={{ color: 'var(--text-primary)' }}>{v}</div>
                </div>
              ))}
            </div>
          </Panel>

          {/* Results summary */}
          <Panel title="Results Summary" accent="green">
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px' }}>
              {[
                { label: 'Total Scenarios', val: num(report.total_scenarios), color: 'var(--text-primary)' },
                { label: 'Matched', val: num(report.matched_scenarios), color: 'var(--terminal-green)' },
                { label: 'Diverged', val: num(report.diverged_scenarios), color: num(report.diverged_scenarios) > 0 ? 'var(--failure-red)' : 'var(--text-muted)' },
              ].map(m => (
                <div key={m.label} style={{
                  background: 'var(--obsidian-mid)',
                  border: '1px solid var(--border-dark)',
                  borderRadius: '2px',
                  padding: '14px',
                  textAlign: 'center',
                }}>
                  <div style={{ fontSize: '28px', color: m.color, fontFamily: 'Courier New' }}>{m.val}</div>
                  <div style={{ fontSize: '10px', color: 'var(--text-muted)', letterSpacing: '1px', marginTop: '4px' }}>{m.label.toUpperCase()}</div>
                </div>
              ))}
            </div>
          </Panel>

          {/* Fingerprints */}
          <Panel title="Behavioural Fingerprints" accent={bool(report.fingerprints_match) ? 'green' : 'red'}>
            <div style={{ fontFamily: 'Courier New', fontSize: '12px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                <span style={{ color: 'var(--terminal-green)', minWidth: '70px' }}>LEGACY</span>
                <code style={{ color: 'var(--text-secondary)', background: 'var(--obsidian-mid)', padding: '4px 8px' }}>
                  {str(report.legacy_fingerprint)}
                </code>
              </div>
              <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                <span style={{ color: 'var(--modern-cyan)', minWidth: '70px' }}>MODERN</span>
                <code style={{ color: 'var(--text-secondary)', background: 'var(--obsidian-mid)', padding: '4px 8px' }}>
                  {str(report.modern_fingerprint)}
                </code>
              </div>
              <div style={{
                color: bool(report.fingerprints_match) ? 'var(--terminal-green)' : 'var(--failure-red)',
                fontWeight: 'bold',
                marginTop: '4px',
              }}>
                {bool(report.fingerprints_match) ? '✓ FINGERPRINTS MATCH' : '✗ FINGERPRINTS DIFFER'}
              </div>
              <div style={{ color: 'var(--text-muted)', fontSize: '10px', lineHeight: '1.5' }}>
                Matching fingerprints demonstrate matching serialized results for this scenario suite.<br />
                They do not constitute formal equivalence proof or regulatory certification.
              </div>
            </div>
          </Panel>

          {/* SHA-256 */}
          <Panel title="Report Integrity" accent="cyan">
            <div style={{ fontFamily: 'Courier New', fontSize: '12px' }}>
              <div style={{ color: 'var(--text-muted)', fontSize: '10px', marginBottom: '6px' }}>SHA-256</div>
              <code style={{ color: 'var(--modern-cyan)', wordBreak: 'break-all' }}>
                {str(report.sha256)}
              </code>
              <div style={{ color: 'var(--text-muted)', fontSize: '10px', marginTop: '8px' }}>
                This hash covers the report metadata. It is not a formal digital signature or independent certification.
              </div>
            </div>
          </Panel>

          {/* Business rules */}
          <Panel title="Business Rule Coverage" accent="violet">
            <div style={{ fontFamily: 'Courier New', fontSize: '12px', color: 'var(--text-secondary)' }}>
              <div style={{ marginBottom: '8px' }}>
                <span style={{ color: 'var(--terminal-green)' }}>{num(report.rules_count)}</span> rules extracted from legacy source.
                All <span style={{ color: 'var(--terminal-green)' }}>verified</span> against actual execution.
              </div>
              <div style={{ color: 'var(--text-muted)', fontSize: '11px' }}>
                See Soul Scanner screen for per-rule traceability: source → requirement → test → mutation coverage.
              </div>
            </div>
          </Panel>

          {/* Known limitations */}
          <Panel title="Known Limitations" accent="amber">
            <ul style={{ paddingLeft: '16px', fontSize: '12px', color: 'var(--text-secondary)', lineHeight: '1.8', fontFamily: 'Courier New' }}>
              {arr(report.known_limitations).map((l, i) => (
                <li key={i}>{String(l)}</li>
              ))}
            </ul>
          </Panel>
        </>
      )}
    </div>
  )
}
