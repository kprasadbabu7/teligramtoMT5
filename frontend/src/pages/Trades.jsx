import { useState } from 'react'
import { useQuery, useQueryClient, useMutation } from '@tanstack/react-query'
import { getTrades, getTradeStats, closeAllTrades, getChannels, getMT5PendingOrders, cancelMT5PendingOrder, getMT5Positions, closeTrade } from '../api'
import { useWebSocket } from '../hooks/useWebSocket'
import { formatDistanceToNow } from 'date-fns'
import { AlertCircle, X, XCircle, Loader2, Clock, Trash2 } from 'lucide-react'

// ── Live MT5 position row ──────────────────────────────────────────────────────
function LivePositionRow({ pos, onClose }) {
  const profit = pos.profit
  return (
    <tr className="border-b border-dark-700 hover:bg-dark-700/40 transition-colors text-sm">
      <td className="px-4 py-3 text-gray-400 font-mono text-xs">#{pos.ticket}</td>
      <td className="px-4 py-3 font-bold text-white">{pos.symbol}</td>
      <td className="px-4 py-3">
        <span className={pos.type === 'BUY' ? 'badge-buy' : 'badge-sell'}>{pos.type}</span>
      </td>
      <td className="px-4 py-3 font-mono text-gray-300">{pos.volume}</td>
      <td className="px-4 py-3 font-mono text-gray-300">{pos.open_price}</td>
      <td className="px-4 py-3 font-mono text-rose-400">{pos.sl || '–'}</td>
      <td className="px-4 py-3 font-mono text-emerald-400">{pos.tp || '–'}</td>
      <td className="px-4 py-3">
        <span className="flex items-center gap-1.5 text-amber-400 text-xs">
          <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />
          Open
        </span>
      </td>
      <td className={`px-4 py-3 font-mono font-bold text-right ${profit >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
        {profit >= 0 ? '+' : ''}{profit?.toFixed(2)}
      </td>
      <td className="px-4 py-3 text-gray-500 text-xs whitespace-nowrap">
        {pos.opened_at ? formatDistanceToNow(new Date(pos.opened_at), { addSuffix: true }) : '–'}
      </td>
      <td className="px-4 py-3">
        <button
          onClick={() => onClose(pos.ticket)}
          className="flex items-center gap-1 text-xs bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 px-2 py-1 rounded transition-colors"
        >
          <XCircle size={12} /> Close
        </button>
      </td>
    </tr>
  )
}

// ── Closed DB trade row ────────────────────────────────────────────────────────
function ClosedTradeRow({ trade }) {
  const [showError, setShowError] = useState(false)
  const profit = trade.profit
  return (
    <>
      <tr className="border-b border-dark-700 hover:bg-dark-700/40 transition-colors text-sm">
        <td className="px-4 py-3 text-gray-400 font-mono text-xs">
          {trade.mt5_ticket ? `#${trade.mt5_ticket}` : `id${trade.id}`}
        </td>
        <td className="px-4 py-3 font-bold text-white">{trade.symbol}</td>
        <td className="px-4 py-3">
          <span className={trade.action === 'BUY' ? 'badge-buy' : 'badge-sell'}>{trade.action}</span>
        </td>
        <td className="px-4 py-3 font-mono text-gray-300">{trade.lot_size}</td>
        <td className="px-4 py-3 font-mono text-gray-300">{trade.entry_price}</td>
        <td className="px-4 py-3 font-mono text-rose-400">{trade.sl || '–'}</td>
        <td className="px-4 py-3 font-mono text-emerald-400">
          {trade.tp || '–'}
          {trade.tp && <span className="text-gray-500 text-xs ml-1">TP{trade.tp_level}</span>}
        </td>
        <td className="px-4 py-3">
          {trade.status === 'closed' ? (
            <span className="text-emerald-400 text-xs">Closed</span>
          ) : (
            <button onClick={() => setShowError(v => !v)} className="flex items-center gap-1 text-rose-400 text-xs hover:text-rose-300">
              <AlertCircle size={12} /> error
            </button>
          )}
        </td>
        <td className={`px-4 py-3 font-mono font-bold text-right ${profit == null ? 'text-gray-500' : profit >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
          {profit != null ? `${profit >= 0 ? '+' : ''}${profit.toFixed(2)}` : '–'}
        </td>
        <td className="px-4 py-3 text-gray-500 text-xs whitespace-nowrap">
          {trade.closed_at ? formatDistanceToNow(new Date(trade.closed_at), { addSuffix: true }) : '–'}
        </td>
        <td className="px-4 py-3" />
      </tr>
      {showError && trade.error_msg && (
        <tr className="bg-rose-950/30">
          <td colSpan={11} className="px-4 py-2">
            <div className="flex items-center justify-between text-xs text-rose-300">
              <span><span className="font-bold text-rose-400">MT5 Error:</span> {trade.error_msg}</span>
              <button onClick={() => setShowError(false)}><X size={12} /></button>
            </div>
          </td>
        </tr>
      )}
    </>
  )
}

// ── Main ──────────────────────────────────────────────────────────────────────
export default function Trades() {
  const qc = useQueryClient()
  const [filter, setFilter] = useState('open')
  const [channelFilter, setChannelFilter] = useState(null)
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')

  const { data: channels = [] } = useQuery({ queryKey: ['channels'], queryFn: getChannels })

  // Open trades → always from MT5 live (accurate fill price / SL / TP / time)
  const { data: posData, refetch: refetchPos } = useQuery({
    queryKey: ['positions'],
    queryFn: getMT5Positions,
    refetchInterval: 5000,
  })
  const livePositions = posData?.positions || []

  // Closed trades → from DB
  const { data: closedTrades = [], isLoading: loadingClosed } = useQuery({
    queryKey: ['trades-closed', channelFilter, startDate, endDate],
    queryFn: () => getTrades(200, 'closed', channelFilter, startDate || undefined, endDate ? endDate + 'T23:59:59' : undefined),
    refetchInterval: 30000,
    enabled: filter === 'closed' || filter === 'all',
  })

  // Error trades from DB
  const { data: errorTrades = [] } = useQuery({
    queryKey: ['trades-error', channelFilter],
    queryFn: () => getTrades(50, 'error', channelFilter),
    enabled: filter === 'error' || filter === 'all',
  })

  const { data: stats } = useQuery({ queryKey: ['trade-stats'], queryFn: getTradeStats, refetchInterval: 10000 })

  useWebSocket((event) => {
    if (['signal_executed', 'positions_updated'].includes(event)) {
      refetchPos()
      qc.invalidateQueries({ queryKey: ['trades-closed'] })
      qc.invalidateQueries({ queryKey: ['trade-stats'] })
    }
  })

  // Close a live MT5 position by ticket
  const { mutate: doCloseByTicket } = useMutation({
    mutationFn: async (ticket) => {
      // Find the DB trade by ticket and close it
      const allOpen = await getTrades(200, 'open')
      const dbTrade = allOpen.find(t => t.mt5_ticket === ticket)
      if (dbTrade) return closeTrade(dbTrade.id)
      // Fallback: close directly via MT5 positions endpoint
      throw new Error('Trade not found in DB')
    },
    onSuccess: () => { refetchPos(); qc.invalidateQueries(['trade-stats']) },
    onError: (e) => alert(e.message),
  })

  const { mutate: doCloseAll, isPending: closingAll } = useMutation({
    mutationFn: closeAllTrades,
    onSuccess: (data) => {
      refetchPos()
      qc.invalidateQueries(['trade-stats'])
      alert(`Closed ${data.closed} trades${data.failed ? `, ${data.failed} failed` : ''}`)
    },
  })

  const { data: pendingData, refetch: refetchPending } = useQuery({
    queryKey: ['mt5-pending'],
    queryFn: getMT5PendingOrders,
    refetchInterval: 10000,
  })
  const pendingOrders = pendingData?.orders || []

  const { mutate: doCancel } = useMutation({
    mutationFn: cancelMT5PendingOrder,
    onSuccess: () => refetchPending(),
  })

  const openCount = livePositions.length

  // What to show in table
  const showOpen = filter === 'open' || filter === 'all'
  const showClosed = filter === 'closed' || filter === 'all'
  const showError = filter === 'error' || filter === 'all'

  const HEADERS = ['Ticket', 'Symbol', 'Type', 'Lots', 'Price', 'SL', 'TP', 'Status', 'P&L', 'Time', '']

  return (
    <div className="p-6 space-y-6">

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-white">Trades</h1>
          <p className="text-gray-400 text-sm">Open positions from MT5 · Closed history from database</p>
        </div>
        {openCount > 0 && (
          <button
            onClick={() => { if (confirm(`Close all ${openCount} open positions on MT5?`)) doCloseAll() }}
            disabled={closingAll}
            className="flex items-center gap-2 bg-rose-600 hover:bg-rose-700 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
          >
            {closingAll ? <Loader2 size={14} className="animate-spin" /> : <XCircle size={14} />}
            Close All ({openCount})
          </button>
        )}
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          {[
            { label: 'Open (MT5)', value: openCount, color: 'text-amber-400' },
            { label: 'Closed (DB)', value: stats.closed_trades, color: 'text-white' },
            { label: 'Win Rate', value: `${stats.win_rate}%`, color: 'text-emerald-400' },
            { label: 'Realized P&L', value: `${(stats.total_profit||0)>=0?'+':''}$${(stats.total_profit||0).toFixed(2)}`, color: (stats.total_profit||0)>=0?'text-emerald-400':'text-rose-400' },
            { label: 'Floating P&L', value: `${livePositions.reduce((s,p)=>s+p.profit,0)>=0?'+':''}$${livePositions.reduce((s,p)=>s+p.profit,0).toFixed(2)}`, color: livePositions.reduce((s,p)=>s+p.profit,0)>=0?'text-emerald-400':'text-rose-400' },
          ].map(({ label, value, color }) => (
            <div key={label} className="card text-center py-3">
              <div className="text-xs text-gray-400 mb-1">{label}</div>
              <div className={`text-lg font-bold ${color}`}>{value}</div>
            </div>
          ))}
        </div>
      )}

      {/* Date range (closed trades only) */}
      {(filter === 'closed' || filter === 'all') && (
        <div className="flex items-center gap-3 flex-wrap">
          <span className="text-xs text-gray-400">Date range:</span>
          <input type="date" className="input text-xs py-1.5 px-2 w-36" value={startDate} onChange={e => setStartDate(e.target.value)} />
          <span className="text-xs text-gray-500">to</span>
          <input type="date" className="input text-xs py-1.5 px-2 w-36" value={endDate} onChange={e => setEndDate(e.target.value)} />
          {(startDate || endDate) && (
            <button onClick={() => { setStartDate(''); setEndDate('') }} className="text-xs text-gray-400 hover:text-gray-200 underline">Clear</button>
          )}
        </div>
      )}

      {/* Channel filter */}
      {channels.length > 1 && (
        <div className="flex gap-2 flex-wrap">
          <button onClick={() => setChannelFilter(null)} className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${channelFilter === null ? 'bg-brand-600 text-white' : 'bg-dark-700 text-gray-400 hover:text-gray-200'}`}>All Channels</button>
          {channels.map(ch => (
            <button key={ch.id} onClick={() => setChannelFilter(ch.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors flex items-center gap-1.5 ${channelFilter === ch.id ? 'bg-brand-600 text-white' : 'bg-dark-700 text-gray-400 hover:text-gray-200'}`}>
              <span className={`w-1.5 h-1.5 rounded-full ${ch.is_active ? 'bg-emerald-400' : 'bg-gray-500'}`} />
              {ch.name}
            </button>
          ))}
        </div>
      )}

      {/* Filter tabs */}
      <div className="flex gap-2 flex-wrap">
        {[
          { id: 'open', label: 'Open', count: openCount },
          { id: 'closed', label: 'Closed', count: stats?.closed_trades || 0 },
          { id: 'error', label: 'Errors', count: errorTrades.length },
          { id: 'all', label: 'All', count: null },
        ].map(f => (
          <button key={f.id} onClick={() => setFilter(f.id)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${filter === f.id ? 'bg-brand-600 text-white' : 'bg-dark-700 text-gray-400 hover:text-gray-200'}`}>
            {f.label}
            {f.count != null && <span className="ml-1.5 opacity-60">{f.count}</span>}
          </button>
        ))}
      </div>

      {/* MT5 Pending Orders */}
      {pendingOrders.length > 0 && (
        <div className="card p-0 overflow-hidden">
          <div className="px-4 py-3 border-b border-dark-600 flex items-center gap-2">
            <Clock size={14} className="text-amber-400" />
            <span className="text-sm font-semibold text-white">MT5 Pending Orders</span>
            <span className="text-xs text-gray-500 ml-1">{pendingOrders.length} waiting to fill</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-dark-600 text-xs text-gray-400">
                  {['Ticket', 'Symbol', 'Type', 'Volume', 'Price', 'SL', 'TP', ''].map((h, i) => (
                    <th key={i} className="px-4 py-2 font-medium text-left">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {pendingOrders.map(o => (
                  <tr key={o.ticket} className="border-b border-dark-700 hover:bg-dark-700/40 text-sm">
                    <td className="px-4 py-2 text-gray-400 font-mono text-xs">#{o.ticket}</td>
                    <td className="px-4 py-2 font-bold text-white">{o.symbol}</td>
                    <td className="px-4 py-2"><span className={o.type.startsWith('BUY') ? 'badge-buy' : 'badge-sell'}>{o.type}</span></td>
                    <td className="px-4 py-2 font-mono text-gray-300">{o.volume}</td>
                    <td className="px-4 py-2 font-mono text-gray-300">{o.price}</td>
                    <td className="px-4 py-2 font-mono text-rose-400">{o.sl ?? '–'}</td>
                    <td className="px-4 py-2 font-mono text-emerald-400">{o.tp ?? '–'}</td>
                    <td className="px-4 py-2">
                      <button onClick={() => { if (confirm(`Cancel pending order #${o.ticket}?`)) doCancel(o.ticket) }}
                        className="flex items-center gap-1 text-xs bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 px-2 py-1 rounded transition-colors">
                        <Trash2 size={12} /> Cancel
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Main table */}
      <div className="card p-0 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-dark-600 text-xs text-gray-400">
                {HEADERS.map((h, i) => (
                  <th key={i} className={`px-4 py-3 font-medium text-left ${h === 'P&L' ? 'text-right' : ''}`}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {showOpen && livePositions.length === 0 && filter === 'open' && (
                <tr><td colSpan={11} className="px-4 py-12 text-center text-gray-500">No open positions in MT5</td></tr>
              )}
              {showOpen && livePositions.map(p => (
                <LivePositionRow key={p.ticket} pos={p} onClose={(ticket) => doCloseByTicket(ticket)} />
              ))}
              {showClosed && closedTrades.map(t => (
                <ClosedTradeRow key={t.id} trade={t} />
              ))}
              {showError && errorTrades.map(t => (
                <ClosedTradeRow key={t.id} trade={t} />
              ))}
              {!showOpen && !loadingClosed && closedTrades.length === 0 && errorTrades.length === 0 && (
                <tr><td colSpan={11} className="px-4 py-12 text-center text-gray-500">No trades found</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      <p className="text-xs text-gray-600 text-center">
        Open positions refresh every 5 seconds from MT5 · Closed trades from database
      </p>
    </div>
  )
}
