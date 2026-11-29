import { useEffect, useState } from 'react'
import type { Screen } from '../App'
import { getHealth } from '../api/client'

interface Props {
  onNavigate: (s: Screen) => void
}

const DEMO_STEPS = [
  { step: 1, label: 'Open the legacy terminal',       screen: 'ghost'   as Screen },
  { step: 2, label: 'Execute a real inventory command', screen: 'ghost'  as Screen },
  { step: 3, label: 'Inspect extracted business rules', screen: 'soul'   as Screen },
  { step: 4, label: 'Run the modern engine',            screen: 'lab'    as Screen },
  { step: 5, label: 'Mirror World — differential verify', screen: 'mirror' as Screen },
  { step: 6, label: 'Ghost Hunter — inject a mutation', screen: 'hunter' as Screen },
  { step: 7, label: 'View the evidence report',        screen: 'report'  as Screen },
]

export default function ResurrectionChamber({ onNavigate }: Props) {
  const [health, setHealth] = useState<{ status: string; version: string; active_mutations: string[] } | null>(null)
  const [err, setErr] = useState('')

  useEffect(() => {
    getHealth()
      .then(h => setHealth(h))
      .catch(() => setErr('Backend offline — start the API server'))
  }, [])

  return (
    <div style={{
      minHeight: '100%',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'flex-start',
      padding: '48px 24px',
      gap: '32px',
      background: 'radial-gradient(ellipse at 50% 0%, #0D1A2A 0%, var(--obsidian) 70%)',
    }}>

      {/* Hero */}
      <div style={{ textAlign: 'center', maxWidth: '720px' }}>
        <div style={{
          fontSize: '11px',
          letterSpacing: '4px',
          color: 'var(--spectral-violet)',
          marginBottom: '12px',
          textTransform: 'uppercase',
        }}>
          KIROWEEN 2026 · RESURRECTION CATEGORY
        </div>
        <h1 style={{
          fontFamily: 'Courier New, monospace',
          fontSize: 'clamp(32px, 5vw, 56px)',
          fontWeight: 'bold',
          color: 'var(--terminal-green)',
          textShadow: '0 0 20px var(--terminal-green), 0 0 60px var(--terminal-green-glow)',
          letterSpacing: '4px',
          lineHeight: 1.1,
        }}>
          GHOST<span style={{ color: 'var(--spectral-violet)' }}>TERMINAL</span>
        </h1>
        <p style={{
          marginTop: '16px',
          fontSize: '18px',
          color: 'var(--text-secondary)',
          letterSpacing: '1px',
        }}>
          Bring dead software back to life.<br />
          <span style={{ color: 'var(--terminal-green)' }}>Prove its soul survived.</span>
        </p>
      </div>

      {/* Status badge */}
      <div style={{
        display: 'flex',
        gap: '12px',
        alignItems: 'center',
        background: 'var(--obsidian-mid)',
        border: '1px solid var(--border-dark)',
        borderRadius: '4px',
        padding: '10px 20px',
        fontSize: '12px',
        fontFamily: 'Courier New, monospace',
      }}>
        {err ? (
          <span style={{ color: 'var(--failure-red)' }}>⚠ {err}</span>
        ) : health ? (
          <>
            <span style={{ color: 'var(--terminal-green)' }}>● SYSTEM READY</span>
            <span style={{ color: 'var(--text-muted)' }}>v{health.version}</span>
            {health.active_mutations.length > 0 && (
              <span style={{ color: 'var(--warning-amber)' }}>
                ⚠ MUTATIONS ACTIVE: {health.active_mutations.join(', ')}
              </span>
            )}
          </>
        ) : (
          <span style={{ color: 'var(--text-muted)' }}>Connecting to PHANTOM-9000...</span>
        )}
      </div>

      {/* Problem statement */}
      <div style={{
        maxWidth: '680px',
        background: 'var(--obsidian-light)',
        border: '1px solid var(--border-dark)',
        borderLeft: '3px solid var(--spectral-violet)',
        borderRadius: '4px',
        padding: '20px 24px',
        fontSize: '13px',
        lineHeight: '1.7',
        color: 'var(--text-secondary)',
      }}>
        <span style={{ color: 'var(--spectral-violet)', fontWeight: 'bold' }}>THE PROBLEM:</span>{' '}
        Organizations replacing legacy software routinely lose undocumented business rules
        in the process. The modern rewrite <em>looks</em> correct — until a production incident
        reveals that inventory has been going negative for months, or that a reconciliation
        discrepancy has been silently accumulating.<br /><br />
        <span style={{ color: 'var(--terminal-green)', fontWeight: 'bold' }}>GHOSTTERMINAL</span>{' '}
        resurrects a 1988-era industrial inventory terminal, extracts its business rules,
        builds an independent modern implementation, and runs deterministic differential
        verification to prove the soul survived — or catch the moment it doesn't.
      </div>

      {/* Guided demo */}
      <div style={{ maxWidth: '680px', width: '100%' }}>
        <div style={{
          fontSize: '11px',
          letterSpacing: '3px',
          color: 'var(--text-muted)',
          marginBottom: '12px',
          textTransform: 'uppercase',
        }}>
          90-SECOND GUIDED DEMONSTRATION
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
          {DEMO_STEPS.map(d => (
            <button
              key={d.step}
              onClick={() => onNavigate(d.screen)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
                background: 'var(--obsidian-mid)',
                border: '1px solid var(--border-dark)',
                borderRadius: '4px',
                padding: '10px 16px',
                cursor: 'pointer',
                textAlign: 'left',
                transition: 'border-color 0.2s, background 0.2s',
                width: '100%',
              }}
              onMouseEnter={e => {
                const el = e.currentTarget as HTMLButtonElement
                el.style.borderColor = 'var(--terminal-green)'
                el.style.background = 'var(--obsidian-light)'
              }}
              onMouseLeave={e => {
                const el = e.currentTarget as HTMLButtonElement
                el.style.borderColor = 'var(--border-dark)'
                el.style.background = 'var(--obsidian-mid)'
              }}
            >
              <span style={{
                fontFamily: 'Courier New, monospace',
                fontSize: '12px',
                color: 'var(--terminal-green)',
                minWidth: '24px',
              }}>
                {String(d.step).padStart(2, '0')}
              </span>
              <span style={{
                fontFamily: 'Courier New, monospace',
                fontSize: '13px',
                color: 'var(--text-secondary)',
              }}>
                {d.label}
              </span>
              <span style={{ marginLeft: 'auto', color: 'var(--text-muted)' }}>→</span>
            </button>
          ))}
        </div>
      </div>

      {/* CTA */}
      <button
        onClick={() => onNavigate('ghost')}
        style={{
          background: 'transparent',
          border: '2px solid var(--terminal-green)',
          color: 'var(--terminal-green)',
          fontFamily: 'Courier New, monospace',
          fontSize: '14px',
          letterSpacing: '3px',
          padding: '14px 40px',
          cursor: 'pointer',
          borderRadius: '2px',
          textTransform: 'uppercase',
          textShadow: '0 0 8px var(--terminal-green)',
          boxShadow: '0 0 16px var(--terminal-green-glow)',
          transition: 'box-shadow 0.3s',
          animation: 'pulse-green 2s ease-in-out infinite',
        }}
      >
        START RESURRECTION ▶
      </button>
    </div>
  )
}
