import { useState, useRef, useEffect, useCallback } from 'react'
import { legacyCommand, legacyReset } from '../../api/client'

interface TerminalLine {
  text: string
  type: 'input' | 'output' | 'error' | 'system'
}

const QUICK_COMMANDS = [
  'HELP',
  'INV LIST',
  'INV SHOW BOLT-M12',
  'INV RECV BOLT-M12 100 A1',
  'INV ISSU BOLT-M12 50 A1',
  'INV ISSU BOLT-M12 9999 A1',
  'INV TRNF BOLT-M12 100 A1 B4',
  'TXN HIST 10',
  'RCN CHECK',
]

const BANNER = `╔══════════════════════════════════════════════════════════════════╗
║          PHANTOM-9000  INDUSTRIAL INVENTORY TERMINAL             ║
║          ACME MANUFACTURING CORP.   PLANT 3  UNIT 9              ║
║          FIRMWARE v2.7.3   BUILD 1988-10-31                      ║
╚══════════════════════════════════════════════════════════════════╝
SYSTEM READY.  TYPE 'HELP' FOR COMMAND REFERENCE.`

export default function TheGhost() {
  const [lines, setLines] = useState<TerminalLine[]>([
    { text: BANNER, type: 'system' },
  ])
  const [input, setInput] = useState('')
  const [history, setHistory] = useState<string[]>([])
  const [histIdx, setHistIdx] = useState(-1)
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [lines])

  useEffect(() => {
    inputRef.current?.focus()
  }, [])

  const append = useCallback((text: string, type: TerminalLine['type']) => {
    setLines(prev => [...prev, { text, type }])
  }, [])

  async function submit(cmd?: string) {
    const command = (cmd ?? input).trim()
    if (!command) return

    append(`> ${command}`, 'input')
    setInput('')
    setHistIdx(-1)
    setHistory(prev => [command, ...prev.slice(0, 99)])
    setLoading(true)

    try {
      const res = await legacyCommand(command)
      const isErr = res.output.startsWith('ERR:')
      append(res.output, isErr ? 'error' : 'output')
    } catch (e) {
      append('ERROR: Backend unreachable. Is the API server running?', 'error')
    } finally {
      setLoading(false)
      inputRef.current?.focus()
    }
  }

  async function reset() {
    try {
      await legacyReset()
      setLines([{ text: BANNER, type: 'system' }])
      setHistory([])
      append('--- SESSION RESET ---', 'system')
    } catch {
      append('ERROR: Reset failed.', 'error')
    }
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Enter') {
      submit()
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      const nextIdx = Math.min(histIdx + 1, history.length - 1)
      setHistIdx(nextIdx)
      setInput(history[nextIdx] ?? '')
    } else if (e.key === 'ArrowDown') {
      e.preventDefault()
      const nextIdx = Math.max(histIdx - 1, -1)
      setHistIdx(nextIdx)
      setInput(nextIdx === -1 ? '' : (history[nextIdx] ?? ''))
    }
  }

  function lineColor(type: TerminalLine['type']) {
    switch (type) {
      case 'input':  return 'var(--terminal-green)'
      case 'output': return '#B8CFAE'
      case 'error':  return 'var(--failure-red)'
      case 'system': return '#6B9A6B'
    }
  }

  return (
    <div style={{
      display: 'flex',
      height: '100%',
      background: 'var(--obsidian)',
      gap: '0',
    }}>
      {/* Terminal panel */}
      <div style={{
        flex: 1,
        display: 'flex',
        flexDirection: 'column',
        fontFamily: '"Courier New", Courier, monospace',
        background: '#050A05',
        borderRight: '1px solid var(--border-dark)',
      }}>
        {/* Header */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '8px 16px',
          background: '#0A140A',
          borderBottom: '1px solid #1A2E1A',
        }}>
          <span style={{ color: '#4ADE80', fontSize: '11px', letterSpacing: '3px' }}>
            ● PHANTOM-9000 TERMINAL
          </span>
          <button
            onClick={reset}
            style={{
              background: 'transparent',
              border: '1px solid #1A2E1A',
              color: '#4A6A4A',
              fontSize: '11px',
              cursor: 'pointer',
              padding: '2px 8px',
              fontFamily: 'Courier New',
              letterSpacing: '1px',
            }}
          >
            RESET SESSION
          </button>
        </div>

        {/* Output area */}
        <div
          onClick={() => inputRef.current?.focus()}
          style={{
            flex: 1,
            overflowY: 'auto',
            padding: '16px',
            fontSize: '13px',
            lineHeight: '1.6',
            cursor: 'text',
          }}
        >
          {lines.map((line, i) => (
            <pre key={i} style={{
              margin: 0,
              whiteSpace: 'pre-wrap',
              wordBreak: 'break-all',
              color: lineColor(line.type),
              fontFamily: '"Courier New", Courier, monospace',
              fontSize: '13px',
            }}>
              {line.text}
            </pre>
          ))}
          {loading && (
            <span style={{ color: '#4ADE80', animation: 'blink 0.8s step-end infinite' }}>
              _
            </span>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          padding: '8px 16px',
          borderTop: '1px solid #1A2E1A',
          background: '#050A05',
          gap: '8px',
        }}>
          <span style={{ color: '#4ADE80', fontSize: '13px', userSelect: 'none' }}>
            {'>'}
          </span>
          <input
            ref={inputRef}
            value={input}
            onChange={e => setInput(e.target.value.toUpperCase())}
            onKeyDown={handleKeyDown}
            disabled={loading}
            aria-label="Terminal command input"
            placeholder="ENTER COMMAND..."
            style={{
              flex: 1,
              background: 'transparent',
              border: 'none',
              outline: 'none',
              color: '#4ADE80',
              fontFamily: '"Courier New", Courier, monospace',
              fontSize: '13px',
              letterSpacing: '0.5px',
              caretColor: '#4ADE80',
            }}
          />
        </div>
      </div>

      {/* Quick commands panel */}
      <div style={{
        width: '220px',
        flexShrink: 0,
        background: 'var(--obsidian-light)',
        display: 'flex',
        flexDirection: 'column',
        borderLeft: '1px solid var(--border-dark)',
      }}>
        <div style={{
          padding: '10px 16px',
          fontSize: '10px',
          letterSpacing: '2px',
          color: 'var(--text-muted)',
          borderBottom: '1px solid var(--border-dark)',
          textTransform: 'uppercase',
        }}>
          Quick Commands
        </div>
        <div style={{ padding: '8px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
          {QUICK_COMMANDS.map(cmd => (
            <button
              key={cmd}
              onClick={() => submit(cmd)}
              disabled={loading}
              style={{
                background: 'transparent',
                border: '1px solid var(--border-dark)',
                borderRadius: '2px',
                color: 'var(--terminal-green)',
                fontFamily: 'Courier New',
                fontSize: '11px',
                padding: '6px 10px',
                cursor: 'pointer',
                textAlign: 'left',
                letterSpacing: '0.5px',
                transition: 'border-color 0.15s, background 0.15s',
              }}
              onMouseEnter={e => {
                ;(e.currentTarget as HTMLButtonElement).style.background = '#0A1A0A'
                ;(e.currentTarget as HTMLButtonElement).style.borderColor = 'var(--terminal-green)'
              }}
              onMouseLeave={e => {
                ;(e.currentTarget as HTMLButtonElement).style.background = 'transparent'
                ;(e.currentTarget as HTMLButtonElement).style.borderColor = 'var(--border-dark)'
              }}
            >
              {cmd}
            </button>
          ))}
        </div>
        <div style={{
          marginTop: 'auto',
          padding: '10px 16px',
          fontSize: '10px',
          color: 'var(--text-muted)',
          borderTop: '1px solid var(--border-dark)',
          lineHeight: '1.6',
        }}>
          ↑↓ Command history<br />
          Enter to execute
        </div>
      </div>
    </div>
  )
}
