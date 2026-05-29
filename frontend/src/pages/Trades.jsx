import { useState } from 'react'
import { useQuery, useQueryClient, useMutation } from '@tanstack/react-query'
import { getTradeStats, getMT5Positions, getMT5History, getMT5PendingOrders,
         cancelMT5PendingOrder, cancelAllPendingOrders, closeTrade, closeAllTrades, getChannels } from '../api'
import { useWebSocket } from '../hooks/useWebSocket'
import { formatDistanceToNow } from 'date-fns'
import { XCircle, Loader2, Clock, Trash2, Ban } from 'lucide-react'

function PositionRow({ pos, onClose }) {
  const p = pos.profit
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
      <td className={`px-4 py-3 font-mono font-bold text-right ${p >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
        {p >= 0 ? '+' : ''}{p?.toFixed(2)}
      </td>
      <td className="px-4 py-3 text-gray-500 text-xs whitespace-nowrap">
        {pos.opened_at ? formatDistanceToNow(new Date(pos.opened_at), { addSuffix: true }) : '–'}
      </td>
      <td className="px-4 py-3 text-xs text-gray-500 font-mono max-w-[120px] truncate">{pos.comment}</td>
      <td className="px-4 py-3">
        <button onClick={() => onClose(pos.ticket)}
          className="flex items-center gap-1 text-xs bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 px-2 py-1 rounded transition-colors">
          <XCircle size={12} /> Close
        </button>
      </td>
    </tr>
  )
}

function DealRow({ deal }) {
  const p = deal.profit
  const net = p + (deal.swap || 0) + (deal.commission || 0)
  return (
    <tr className="border-b border-dark-700 hover:bg-dark-700/40 transition-colors text-sm">
      <td className="px-4 py-3 text-gray-400 font-mono text-xs">#{deal.position_id}</td>
      <td className="px-4 py-3 font-bold text-white">{deal.symbol}</td>
      <td className="px-4 py-3">
        <span className={deal.type === 'BUY' ? 'badge-buy' : 'badge-sell'}>{deal.type}</span>
      </td>
      <td className="px-4 py-3 font-mono text-gray-300">{deal.volume}</td>
      <td className="px-4 py-3 font-mono text-gray-300">{deal.price}</td>
      <td className="px-4 py-3 text-gray-500">–</td>
      <td className="px-4 py-3 text-gray-500">–</td>
      <td className="px-4 py-3 text-emerald-400 text-xs">Closed</td>
      <td className={`px-4 py-3 font-mono font-bold text-right ${net >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
        {net >= 0 ? '+' : ''}{net.toFixed(2)}
      </td>
      <td className="px-4 py-3 text-gray-500 text-xs whitespace-nowrap">
        {deal.time ? formatDistanceToNow(new Date(deal.time), { addSuffix: true }) : '–'}
      </td>
      <td className="px-4 py-3 text-xs text-gray-500 font-mono max-w-[120px] truncate">{deal.comment}</td>
      <td className="px-4 py-3" />
    </tr>
  )
}

export default function Trades() {
  const qc = useQueryClient()
  const [tab, setTab] = useState('open')
  const [historyHours, setHistoryHours] = useState(24)

  const { data: posData, refetch: refetchPos } = useQuery({
    queryKey: ['positions'],
    queryFn: getMT5Positions,
    refetchInterval: 5000,
  })
  const positions = posData?.positions || []

  const { data: histData } = useQuery({
    queryKey: ['history', historyHours],
    queryFn: () => getMT5History(historyHours),
    refetchInterval: 30000,
    enabled: tab === 'history',
  })
  const deals = histData?.deals || []

  const { data: pendingData, refetch: refetchPending } = useQuery({
    queryKey: ['mt5-pending'],
    queryFn: getMT5PendingOrders,
    refetchInterval: 10000,
  })
  const pendingOrders = pendingData?.orders || []

  const { data: stats } = useQuery({
    queryKey: ['trade-stats', historyHours],
    queryFn: () => getTradeStats({ hours: historyHours }),
    refetchInterval: 15000,
  })

  useWebSocket((event) => {
    if (['signal_executed', 'positions_updated', 'trailing_sl_applied'].includes(event)) {
      refetchPos()
      qc.invalidateQueries({ queryKey: ['trade-stats'] })
      qc.invalidateQueries({ queryKey: ['history'] })
    }
  })

  const { mutate: doClose } = useMutation({
    mutationFn: (ticket) => closeTrade(ticket),
    onSuccess: () => { refetchPos(); qc.invalidateQueries(['trade-stats']) },
    onError: (e) => alert(e.response?.data?.detail || e.message),
  })

  const { mutate: doCloseAll, isPending: closingAll } = useMutation({
    mutationFn: closeAllTrades,
    onSuccess: (data) => {
      refetchPos()
      qc.invalidateQueries(['trade-stats'])
      alert(`Closed ${data.closed} trades${data.failed ? `, ${data.failed} failed` : ''}`)
    },
  })

  const { mutate: doCancel } = useMutation({
    mutationFn: cancelMT5PendingOrder,
    onSuccess: () => refetchPending(),
  })

  const { mutate: doCancelAll, isPending: cancellingAll } = useMutation({
    mutationFn: cancelAllPendingOrders,
    onSuccess: (data) => {
      refetchPending()
      qc.invalidateQueries(['trade-stats'])
      alert(`Cancelled ${data.cancelled} orders${data.failed ? `, ${data.failed} failed` : ''}`)
    },
  })

  const HEADERS = ['Ticket', 'Symbol', 'Type', 'Lots', 'Price', 'SL', 'TP', 'Status', 'P&L', 'Time', 'Comment', '']

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-xl font-bold text-white">Trades</h1>
          <p className="text-gray-400 text-sm">Live from MT5 — always accurate</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => { if (confirm(`Cancel all ${pendingOrders.length} pending orders?`)) doCancelAll() }}
            disabled={cancellingAll || pendingOrders.length === 0}
            className="flex items-center gap-2 bg-amber-600 hover:bg-amber-700 disabled:opacity-40 disabled:cursor-not-allowed text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
          >
            {cancellingAll ? <Loader2 size={14} className="animate-spin" /> : <Ban size={14} />}
            Cancel All Pending{pendingOrders.length > 0 ? ` (${pendingOrders.length})` : ''}
          </button>
          <button
            onClick={() => { if (confirm(`Close all ${positions.length} open positions?`)) doCloseAll() }}
            disabled={closingAll || positions.length === 0}
            className="flex items-center gap-2 bg-rose-600 hover:bg-rose-700 disabled:opacity-40 disabled:cursor-not-allowed text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
          >
            {closingAll ? <Loader2 size={14} className="animate-spin" /> : <XCircle size={14} />}
            Close All Positions{positions.length > 0 ? ` (${positions.length})` : ''}
          </button>
        </div>
      </div>

      {/* Stats */}
      {stats && (() => {
        const periodLabel = {
          24: '24h', 48: '48h', 168: '7d', 720: '30d', 2160: '90d', 8760: '1yr'
        }[historyHours] || `${historyHours}h`
        return (
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            {[
              { label: 'Open (MT5)', value: positions.length, color: 'text-amber-400' },
              { label: `Closed (${periodLabel})`, value: stats.closed_trades, color: 'text-white' },
              { label: `Win Rate (${periodLabel})`, value: `${stats.win_rate}%`, color: 'text-emerald-400' },
              { label: `Realized P&L (${periodLabel})`, value: `${stats.total_profit >= 0 ? '+' : ''}$${stats.total_profit?.toFixed(2)}`, color: stats.total_profit >= 0 ? 'text-emerald-400' : 'text-rose-400' },
              { label: 'Floating P&L', value: `${stats.floating_profit >= 0 ? '+' : ''}$${stats.floating_profit?.toFixed(2)}`, color: stats.floating_profit >= 0 ? 'text-emerald-400' : 'text-rose-400' },
            ].map(({ label, value, color }) => (
              <div key={label} className="card text-center py-3">
                <div className="text-xs text-gray-400 mb-1">{label}</div>
                <div className={`text-lg font-bold ${color}`}>{value}</div>
              </div>
            ))}
          </div>
        )
      })()}

      {/* Tabs */}
      <div className="flex gap-2">
        {[
          { id: 'open', label: 'Open', count: positions.length },
          { id: 'pending', label: 'Pending', count: pendingOrders.length },
          { id: 'history', label: 'History (24h)', count: null },
        ].map(t => (
          <button key={t.id} onClick={() => setTab(t.id)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${tab === t.id ? 'bg-brand-600 text-white' : 'bg-dark-700 text-gray-400 hover:text-gray-200'}`}>
            {t.label}
            {t.count != null && <span className="ml-1.5 opacity-60">{t.count}</span>}
          </button>
        ))}
        {tab === 'history' && (
          <select value={historyHours} onChange={e => setHistoryHours(Number(e.target.value))}
            className="ml-auto input text-xs py-1 px-2 w-32">
            <option value={24}>Last 24h</option>
            <option value={48}>Last 48h</option>
            <option value={168}>Last 7 days</option>
            <option value={720}>Last 30 days</option>
            <option value={2160}>Last 90 days</option>
            <option value={8760}>Last 1 year</option>
          </select>
        )}
      </div>

      {/* Pending orders */}
      {tab === 'pending' && (
        <div className="card p-0 overflow-hidden">
          <div className="px-4 py-3 border-b border-dark-600 flex items-center gap-2">
            <Clock size={14} className="text-amber-400" />
            <span className="text-sm font-semibold text-white">MT5 Pending Orders</span>
          </div>
          {pendingOrders.length === 0 ? (
            <div className="px-4 py-12 text-center text-gray-500">No pending orders</div>
          ) : (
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
                        <button onClick={() => { if (confirm(`Cancel #${o.ticket}?`)) doCancel(o.ticket) }}
                          className="flex items-center gap-1 text-xs bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 px-2 py-1 rounded">
                          <Trash2 size={12} /> Cancel
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Open / History table */}
      {(tab === 'open' || tab === 'history') && (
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
                {tab === 'open' && positions.length === 0 && (
                  <tr><td colSpan={12} className="px-4 py-12 text-center text-gray-500">No open positions in MT5</td></tr>
                )}
                {tab === 'open' && positions.map(p => (
                  <PositionRow key={p.ticket} pos={p} onClose={doClose} />
                ))}
                {tab === 'history' && deals.length === 0 && (
                  <tr><td colSpan={12} className="px-4 py-12 text-center text-gray-500">No closed trades in the selected period</td></tr>
                )}
                {tab === 'history' && deals.map(d => (
                  <DealRow key={d.ticket} deal={d} />
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <p className="text-xs text-gray-600 text-center">
        {tab === 'open' ? 'Positions refresh every 5s from MT5' : 'History fetched directly from MT5 — no database'}
      </p>
    </div>
  )
}
