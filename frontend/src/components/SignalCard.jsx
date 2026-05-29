import { formatDistanceToNow } from 'date-fns'

function Badge({ action }) {
  if (action === 'BUY') return <span className="badge-buy">BUY</span>
  if (action === 'SELL') return <span className="badge-sell">SELL</span>
  if (action === 'CLOSE') return <span className="badge-close">CLOSE</span>
  return <span className="bg-gray-600/30 text-gray-400 text-xs font-bold px-2 py-0.5 rounded">{action}</span>
}

function StatusDot({ status }) {
  const colors = {
    executed: 'bg-emerald-400',
    pending: 'bg-amber-400 animate-pulse',
    needs_sl: 'bg-orange-400 animate-pulse',
    failed: 'bg-rose-400',
    skipped: 'bg-gray-500',
  }
  return <span className={`w-2 h-2 rounded-full inline-block ${colors[status] || 'bg-gray-500'}`} />
}

export default function SignalCard({ signal }) {
  const tps = [signal.tp1, signal.tp2, signal.tp3, signal.tp4, signal.tp5].filter(Boolean)
  const age = signal.received_at
    ? formatDistanceToNow(new Date(signal.received_at), { addSuffix: true })
    : ''

  return (
    <div className="card hover:border-dark-500 transition-colors">
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className="font-bold text-white">{signal.symbol || '?'}</span>
          <Badge action={signal.action} />
          <StatusDot status={signal.status} />
        </div>
        <span className="text-xs text-gray-500">{age}</span>
      </div>

      {signal.channel_name && (
        <div className="mb-2">
          <span className="text-xs bg-sky-500/15 text-sky-400 px-2 py-0.5 rounded-full font-medium">
            📡 {signal.channel_name}
          </span>
        </div>
      )}

      {signal.parsed_ok && signal.action !== 'CLOSE' && (
        <div className="grid grid-cols-3 gap-2 text-xs mb-3">
          {signal.entry_price && (
            <div className="bg-dark-700 rounded p-2">
              <div className="text-gray-400 mb-0.5">Entry</div>
              <div className="font-mono font-bold text-white">{signal.entry_price}</div>
            </div>
          )}
          {signal.sl && (
            <div className="bg-dark-700 rounded p-2">
              <div className="text-gray-400 mb-0.5">SL</div>
              <div className="font-mono font-bold text-rose-400">{signal.sl}</div>
            </div>
          )}
          {tps.length > 0 && (
            <div className="bg-dark-700 rounded p-2">
              <div className="text-gray-400 mb-0.5">TP ({tps.length})</div>
              <div className="font-mono font-bold text-emerald-400">{tps[0]}</div>
            </div>
          )}
        </div>
      )}

      {tps.length > 1 && (
        <div className="flex gap-1.5 flex-wrap mb-3">
          {tps.map((tp, i) => (
            <span key={i} className="text-xs bg-emerald-500/10 text-emerald-400 px-2 py-0.5 rounded font-mono">
              TP{i + 1}: {tp}
            </span>
          ))}
        </div>
      )}

      <div className="text-xs text-gray-500 truncate italic">
        "{signal.raw_text?.slice(0, 100)}"
      </div>
    </div>
  )
}
