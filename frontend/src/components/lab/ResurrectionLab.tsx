import { useEffect, useState } from 'react'
import { modernItems, modernTransactions, modernReceive, modernIssue, modernTransfer, modernReset } from '../../api/client'
import type { InventoryItem, Transaction, OperationResult } from '../../types/api'
import Panel from '../shared/Panel'

type OpType = 'receive' | 'issue' | 'transfer'

export default function ResurrectionLab() {
  const [items, setItems] = useState<InventoryItem[]>([])
  const [transactions, setTransactions] = useState<Transaction[]>([])
  const [op, setOp] = useState<OpType>('receive')
  const [itemId, setItemId] = useState('')
  const [qty, setQty] = useState('')
  const [loc, setLoc] = useState('A1')
  const [locTo, setLocTo] = useState('B1')
  const [result, setResult] = useState<OperationResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [err, setErr] = useState('')

  async function refresh() {
    try {
      const [itemsRes, txRes] = await Promise.all([modernItems(), modernTransactions()])
      setItems(itemsRes.items)
      setTransactions(txRes.transactions)
    } catch {
      setErr('Failed to load data')
    }
  }

  useEffect(() => { refresh() }, [])

  async function execute() {
    const quantity = parseInt(qty, 10)
    if (!itemId || isNaN(quantity)) {
      setResult({ success: false, message: 'Item ID and valid quantity required' })
      return
    }
    setLoading(true)
    setResult(null)
    try {
      let res: OperationResult
      if (op === 'receive') res = await modernReceive(itemId.toUpperCase(), quantity, loc.toUpperCase())
      else if (op === 'issue') res = await modernIssue(itemId.toUpperCase(), quantity, loc.toUpperCase())
      else res = await modernTransfer(itemId.toUpperCase(), quantity, loc.toUpperCase(), locTo.toUpperCase())
      setResult(res)
      await refresh()
    } catch (e) {
      setResult({ success: false, message: String(e) })
    } finally {
      setLoading(false)
    }
  }

  async function doReset() {
    await modernReset()
    await refresh()
    setResult(null)
  }

  const inputStyle: React.CSSProperties = {
    background: 'var(--obsidian-mid)',
    border: '1px solid var(--border-mid)',
    borderRadius: '2px',
    color: 'var(--text-primary)',
    fontFamily: 'Courier New',
    fontSize: '13px',
    padding: '8px 12px',
    outline: 'none',
    width: '100%',
  }

  return (
    <div style={{ display: 'flex', height: '100%', gap: '0' }}>
      {/* Operations panel */}
      <div style={{
        width: '340px',
        flexShrink: 0,
        borderRight: '1px solid var(--border-dark)',
        overflowY: 'auto',
        background: 'var(--obsidian-light)',
        padding: '20px',
        display: 'flex',
        flexDirection: 'column',
        gap: '16px',
      }}>
        <div style={{
          fontSize: '11px',
          letterSpacing: '2px',
          color: 'var(--modern-cyan)',
          textTransform: 'uppercase',
        }}>
          ⚗ Modern Engine Operations
        </div>

        {/* Op type selector */}
        <div style={{ display: 'flex', gap: '4px' }}>
          {(['receive', 'issue', 'transfer'] as OpType[]).map(o => (
            <button
              key={o}
              onClick={() => setOp(o)}
              style={{
                flex: 1,
                padding: '6px',
                background: op === o ? 'var(--modern-cyan-dim)' : 'var(--obsidian-mid)',
                border: `1px solid ${op === o ? 'var(--modern-cyan)' : 'var(--border-dark)'}`,
                color: op === o ? 'var(--modern-cyan)' : 'var(--text-secondary)',
                fontFamily: 'Courier New',
                fontSize: '11px',
                cursor: 'pointer',
                borderRadius: '2px',
                letterSpacing: '1px',
                textTransform: 'uppercase',
              }}
            >
              {o}
            </button>
          ))}
        </div>

        {/* Form */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
          <div>
            <label style={{ fontSize: '10px', color: 'var(--text-muted)', letterSpacing: '1px', display: 'block', marginBottom: '4px' }}>
              ITEM ID
            </label>
            <input
              value={itemId}
              onChange={e => setItemId(e.target.value.toUpperCase())}
              placeholder="e.g. BOLT-M12"
              style={inputStyle}
              list="item-list"
            />
            <datalist id="item-list">
              {items.map(i => <option key={i.item_id} value={i.item_id} />)}
            </datalist>
          </div>
          <div>
            <label style={{ fontSize: '10px', color: 'var(--text-muted)', letterSpacing: '1px', display: 'block', marginBottom: '4px' }}>
              QUANTITY
            </label>
            <input
              value={qty}
              onChange={e => setQty(e.target.value)}
              placeholder="Positive integer"
              type="number"
              min={1}
              style={inputStyle}
            />
          </div>
          <div>
            <label style={{ fontSize: '10px', color: 'var(--text-muted)', letterSpacing: '1px', display: 'block', marginBottom: '4px' }}>
              {op === 'transfer' ? 'FROM LOCATION' : 'LOCATION'}
            </label>
            <input
              value={loc}
              onChange={e => setLoc(e.target.value.toUpperCase())}
              placeholder="A1"
              maxLength={2}
              style={inputStyle}
            />
          </div>
          {op === 'transfer' && (
            <div>
              <label style={{ fontSize: '10px', color: 'var(--text-muted)', letterSpacing: '1px', display: 'block', marginBottom: '4px' }}>
                TO LOCATION
              </label>
              <input
                value={locTo}
                onChange={e => setLocTo(e.target.value.toUpperCase())}
                placeholder="B1"
                maxLength={2}
                style={inputStyle}
              />
            </div>
          )}
        </div>

        {/* Execute */}
        <button
          onClick={execute}
          disabled={loading}
          style={{
            background: loading ? 'var(--border-dark)' : 'var(--modern-cyan-dim)',
            border: `1px solid var(--modern-cyan)`,
            color: 'var(--modern-cyan)',
            fontFamily: 'Courier New',
            fontSize: '13px',
            padding: '10px',
            cursor: loading ? 'not-allowed' : 'pointer',
            borderRadius: '2px',
            letterSpacing: '2px',
            textTransform: 'uppercase',
          }}
        >
          {loading ? 'EXECUTING...' : 'EXECUTE'}
        </button>

        {/* Result */}
        {result && (
          <div style={{
            background: result.success ? '#051A05' : '#1A0505',
            border: `1px solid ${result.success ? 'var(--terminal-green)' : 'var(--failure-red)'}`,
            borderRadius: '2px',
            padding: '12px',
            fontSize: '12px',
            fontFamily: 'Courier New',
            color: result.success ? 'var(--terminal-green)' : 'var(--failure-red)',
            lineHeight: '1.6',
          }}>
            <strong>{result.success ? '✓ ACCEPTED' : '✗ REJECTED'}</strong>
            <div style={{ marginTop: '4px', color: 'var(--text-secondary)' }}>{result.message}</div>
            {result.quantity_before !== undefined && (
              <div style={{ color: 'var(--text-muted)', marginTop: '4px' }}>
                {result.quantity_before} → {result.quantity_after}
              </div>
            )}
          </div>
        )}

        {err && <div style={{ color: 'var(--failure-red)', fontSize: '12px' }}>{err}</div>}

        <button
          onClick={doReset}
          style={{
            marginTop: 'auto',
            background: 'transparent',
            border: '1px solid var(--border-mid)',
            color: 'var(--text-muted)',
            fontFamily: 'Courier New',
            fontSize: '11px',
            padding: '6px',
            cursor: 'pointer',
            borderRadius: '2px',
            letterSpacing: '1px',
          }}
        >
          RESET ENGINE STATE
        </button>
      </div>

      {/* Inventory & transactions */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        <Panel title="Inventory State" accent="cyan">
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px', fontFamily: 'Courier New' }}>
              <thead>
                <tr>
                  {['ITEM ID', 'DESCRIPTION', 'QTY', 'UNIT', 'LOC', 'REORD', 'MAX'].map(h => (
                    <th key={h} style={{
                      padding: '6px 10px',
                      textAlign: 'left',
                      color: 'var(--text-muted)',
                      borderBottom: '1px solid var(--border-dark)',
                      fontWeight: 'normal',
                      fontSize: '10px',
                      letterSpacing: '1px',
                    }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {items.map(item => (
                  <tr key={item.item_id} style={{ borderBottom: '1px solid #111' }}>
                    <td style={{ padding: '6px 10px', color: 'var(--modern-cyan)' }}>{item.item_id}</td>
                    <td style={{ padding: '6px 10px', color: 'var(--text-secondary)' }}>{item.description}</td>
                    <td style={{
                      padding: '6px 10px',
                      color: item.quantity <= item.reorder_point
                        ? 'var(--warning-amber)'
                        : item.quantity < 0
                        ? 'var(--failure-red)'
                        : 'var(--text-primary)',
                      fontWeight: item.quantity < 0 ? 'bold' : 'normal',
                    }}>
                      {item.quantity}
                    </td>
                    <td style={{ padding: '6px 10px', color: 'var(--text-muted)' }}>{item.unit}</td>
                    <td style={{ padding: '6px 10px', color: 'var(--text-secondary)' }}>{item.location}</td>
                    <td style={{ padding: '6px 10px', color: 'var(--text-muted)' }}>{item.reorder_point}</td>
                    <td style={{ padding: '6px 10px', color: 'var(--text-muted)' }}>{item.max_quantity}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>

        <Panel title="Recent Transactions" accent="cyan">
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '11px', fontFamily: 'Courier New' }}>
              <thead>
                <tr>
                  {['TX-ID', 'OP', 'ITEM', 'QTY', 'STATUS'].map(h => (
                    <th key={h} style={{
                      padding: '5px 8px',
                      textAlign: 'left',
                      color: 'var(--text-muted)',
                      borderBottom: '1px solid var(--border-dark)',
                      fontWeight: 'normal',
                      fontSize: '10px',
                    }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {[...transactions].reverse().map(tx => (
                  <tr key={tx.tx_id} style={{ borderBottom: '1px solid #111' }}>
                    <td style={{ padding: '5px 8px', color: 'var(--text-muted)' }}>{tx.tx_id}</td>
                    <td style={{ padding: '5px 8px', color: 'var(--modern-cyan)' }}>{tx.operation}</td>
                    <td style={{ padding: '5px 8px', color: 'var(--text-secondary)' }}>{tx.item_id}</td>
                    <td style={{ padding: '5px 8px', color: 'var(--text-primary)' }}>{tx.quantity}</td>
                    <td style={{ padding: '5px 8px', color: tx.status === 'OK' ? 'var(--terminal-green)' : 'var(--failure-red)' }}>
                      {tx.status}
                    </td>
                  </tr>
                ))}
                {transactions.length === 0 && (
                  <tr>
                    <td colSpan={5} style={{ padding: '12px', color: 'var(--text-muted)', textAlign: 'center' }}>
                      No transactions yet
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </Panel>
      </div>
    </div>
  )
}
