interface PanelProps {
  title?: string
  accent?: 'green' | 'cyan' | 'violet' | 'amber' | 'red'
  children: React.ReactNode
  style?: React.CSSProperties
}

const ACCENT_COLORS = {
  green: 'var(--terminal-green)',
  cyan:  'var(--modern-cyan)',
  violet:'var(--spectral-violet)',
  amber: 'var(--warning-amber)',
  red:   'var(--failure-red)',
}

export default function Panel({ title, accent = 'green', children, style }: PanelProps) {
  const color = ACCENT_COLORS[accent]
  return (
    <div style={{
      background: 'var(--obsidian-light)',
      border: `1px solid var(--border-dark)`,
      borderTop: `2px solid ${color}`,
      borderRadius: '4px',
      overflow: 'hidden',
      ...style,
    }}>
      {title && (
        <div style={{
          padding: '8px 16px',
          borderBottom: '1px solid var(--border-dark)',
          color,
          fontSize: '11px',
          letterSpacing: '2px',
          fontFamily: 'Courier New, monospace',
          textTransform: 'uppercase',
        }}>
          {title}
        </div>
      )}
      <div style={{ padding: '16px' }}>
        {children}
      </div>
    </div>
  )
}
