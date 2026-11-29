import type { Screen } from '../../App'

interface NavBarProps {
  screens: { id: Screen; label: string; icon: string }[]
  current: Screen
  onNavigate: (s: Screen) => void
}

export default function NavBar({ screens, current, onNavigate }: NavBarProps) {
  return (
    <nav style={{
      display: 'flex',
      alignItems: 'center',
      background: 'var(--obsidian-mid)',
      borderBottom: '1px solid var(--border-dark)',
      padding: '0 16px',
      height: '48px',
      gap: '4px',
      flexShrink: 0,
    }}>
      {/* Logo */}
      <span style={{
        fontFamily: 'Courier New, monospace',
        fontSize: '14px',
        fontWeight: 'bold',
        color: 'var(--terminal-green)',
        textShadow: '0 0 8px var(--terminal-green)',
        marginRight: '16px',
        letterSpacing: '2px',
        whiteSpace: 'nowrap',
      }}>
        GHOST<span style={{ color: 'var(--spectral-violet)' }}>TERMINAL</span>
      </span>

      {/* Nav items */}
      {screens.map(s => (
        <button
          key={s.id}
          onClick={() => onNavigate(s.id)}
          aria-current={current === s.id ? 'page' : undefined}
          style={{
            background: current === s.id ? 'var(--border-dark)' : 'transparent',
            border: 'none',
            borderBottom: current === s.id
              ? '2px solid var(--terminal-green)'
              : '2px solid transparent',
            color: current === s.id ? 'var(--terminal-green)' : 'var(--text-secondary)',
            padding: '0 10px',
            height: '48px',
            cursor: 'pointer',
            fontFamily: 'Courier New, monospace',
            fontSize: '11px',
            letterSpacing: '0.5px',
            transition: 'color 0.2s, border-color 0.2s',
            whiteSpace: 'nowrap',
          }}
          onMouseEnter={e => {
            if (current !== s.id) {
              (e.target as HTMLButtonElement).style.color = 'var(--text-primary)'
            }
          }}
          onMouseLeave={e => {
            if (current !== s.id) {
              (e.target as HTMLButtonElement).style.color = 'var(--text-secondary)'
            }
          }}
        >
          <span style={{ marginRight: '4px' }}>{s.icon}</span>
          {s.label}
        </button>
      ))}
    </nav>
  )
}
