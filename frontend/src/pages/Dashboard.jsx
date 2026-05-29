import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { getTradeStats, getMT5Account, getSignals, getMT5Positions, getChannels } from '../api'
import { useWebSocket } from '../hooks/useWebSocket'
import { TrendingUp, Activity, DollarSign, Target, Zap } from 'lucide-react'
import SignalCard from '../components/SignalCard'

function StatCard({ icon: Icon, label, value, sub, color = 'brand' }) {
  const colors = {
    brand: 'text-brand-500', green: 'text-emerald-400',
    red: 'text-rose-400', amber: 'text-amber-400',
  }
  return (
    <div className="card flex items-center gap-4">
      <div className={`p-3 rounded-xl bg-dark-700 ${colors[color]}`}>
        <Icon size={22} />
      </div>
      <div>
        <div className="text-gray-400 text-xs">{label}</div>
        <div className="text-2xl font-bold text-white">{value}</div>
        {sub && <div className="text-xs text-gray-500">{sub}</div>}
      </div>
    </div>
  )
}

export default function Dashboard() {
  const qc = useQueryClient()
  const [channelFilter, setChannelFilter] = useState(null)
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')

  const { data: stats } = useQuery({
    queryKey: ['trade-stats', startDate, endDate],
    queryFn: () => getTradeStats({ from_date: startDate || null, to_date: endDate || null }),
    refetchInterval: 10000,
  })
  const { data: account } = useQuery({ queryKey: ['mt5-account'], queryFn: getMT5Account, refetchInterval: 10000 })
  const { data: channels = [] } = useQuery({ queryKey: ['channels'], queryFn: getChannels })
  const { data: signals = [] } = useQuery({
    queryKey: ['signals', 10, channelFilter, startDate, endDate],
    queryFn: () => getSignals(10, channelFilter, startDate || undefined, endDate ? endDate + 'T23:59:59' : undefined),
    refetchInterval: 15000,
  })
  const { data: posData } = useQuery({ queryKey: ['positions'], queryFn: getMT5Positions, refetchInterval: 10000 })

  useWebSocket((event) => {
    if (event === 'new_signal' || event === 'signal_executed') {
      qc.invalidateQueries({ queryKey: ['signals'] })
      qc.invalidateQueries({ queryKey: ['trade-stats'] })
    }
  })

  const positions = posData?.positions || []

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="text-xl font-bold text-white">Dashboard</h1>
        <p className="text-gray-400 text-sm">Real-time overview of your signal copier</p>
      </div>

      {/* Date range filter */}
      <div className="flex items-center gap-3 flex-wrap">
        <span className="text-xs text-gray-400">Date range:</span>
        <input type="date" className="input text-xs py-1.5 px-2 w-36" value={startDate} onChange={e => setStartDate(e.target.value)} />
        <span className="text-xs text-gray-500">to</span>
        <input type="date" className="input text-xs py-1.5 px-2 w-36" value={endDate} onChange={e => setEndDate(e.target.value)} />
        {(startDate || endDate) && (
          <button onClick={() => { setStartDate(''); setEndDate('') }} className="text-xs text-gray-400 hover:text-gray-200 underline">Clear</button>
        )}
      </div>

      {/* Channel filter tabs */}
      {channels.length > 1 && (
        <div className="flex gap-2 flex-wrap">
          <button
            onClick={() => setChannelFilter(null)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
              channelFilter === null ? 'bg-brand-600 text-white' : 'bg-dark-700 text-gray-400 hover:text-gray-200'
            }`}
          >
            All Channels
          </button>
          {channels.map(ch => (
            <button
              key={ch.id}
              onClick={() => setChannelFilter(ch.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors flex items-center gap-1.5 ${
                channelFilter === ch.id ? 'bg-brand-600 text-white' : 'bg-dark-700 text-gray-400 hover:text-gray-200'
              }`}
            >
              <span className={`w-1.5 h-1.5 rounded-full ${ch.is_active ? 'bg-emerald-400' : 'bg-gray-500'}`} />
              {ch.name}
            </button>
          ))}
        </div>
      )}

      {/* Stats */}
      {(() => {
        const rangeLabel = startDate || endDate
          ? `${startDate || '…'} → ${endDate || 'today'}`
          : 'Last 24h'
        return (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard icon={DollarSign} label="Balance" value={`$${account?.balance?.toFixed(2) || '–'}`}
              sub={`Equity: $${account?.equity?.toFixed(2) || '–'}`} color="brand" />
            <StatCard icon={TrendingUp} label={`Realized P&L`}
              value={`${(stats?.total_profit || 0) >= 0 ? '+' : ''}$${stats?.total_profit?.toFixed(2) || '0.00'}`}
              sub={`Float: ${(stats?.floating_profit || 0) >= 0 ? '+' : ''}$${stats?.floating_profit?.toFixed(2) || '0.00'} · ${rangeLabel}`}
              color={(stats?.total_profit || 0) >= 0 ? 'green' : 'red'} />
            <StatCard icon={Target} label="Win Rate"
              value={`${stats?.win_rate || 0}%`}
              sub={`${stats?.wins || 0}W / ${stats?.losses || 0}L · ${rangeLabel}`} color="green" />
            <StatCard icon={Activity} label="Open Trades" value={stats?.open_trades || 0}
              sub={`${positions.length} live positions`} color="amber" />
          </div>
        )
      })()}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Live Positions */}
        <div className="card">
          <h2 className="font-semibold text-white mb-4 flex items-center gap-2">
            <Zap size={16} className="text-amber-400" /> Live MT5 Positions
          </h2>
          {positions.length === 0 ? (
            <div className="text-center text-gray-500 py-8 text-sm">No open positions</div>
          ) : (
            <div className="space-y-2">
              {positions.map(p => (
                <div key={p.ticket} className="flex items-center justify-between bg-dark-700 rounded-lg px-3 py-2 text-sm">
                  <div className="flex items-center gap-2">
                    <span className={`font-bold text-xs ${p.type === 'BUY' ? 'text-emerald-400' : 'text-rose-400'}`}>{p.type}</span>
                    <span className="text-white font-medium">{p.symbol}</span>
                    <span className="text-gray-400">{p.volume} lot</span>
                  </div>
                  <span className={`font-mono font-bold ${p.profit >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                    {p.profit >= 0 ? '+' : ''}{p.profit?.toFixed(2)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recent Signals */}
        <div className="card">
          <h2 className="font-semibold text-white mb-4 flex items-center gap-2">
            <Activity size={16} className="text-brand-500" />
            Recent Signals
            {channelFilter && (
              <span className="text-xs text-brand-400 font-normal">
                — {channels.find(c => c.id === channelFilter)?.name}
              </span>
            )}
          </h2>
          <div className="space-y-3 max-h-80 overflow-y-auto">
            {signals.length === 0 ? (
              <div className="text-center text-gray-500 py-8 text-sm">No signals yet — waiting for Telegram messages...</div>
            ) : (
              signals.slice(0, 5).map(s => <SignalCard key={s.id} signal={s} />)
            )}
          </div>
        </div>
      </div>

      {/* MT5 Account Details */}
      {account && (
        <div className="card">
          <h2 className="font-semibold text-white mb-4">MT5 Account</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            {[
              { label: 'Account', value: account.login },
              { label: 'Server', value: account.server },
              { label: 'Leverage', value: `1:${account.leverage}` },
              { label: 'Currency', value: account.currency },
              { label: 'Balance', value: `$${account.balance?.toFixed(2)}` },
              { label: 'Equity', value: `$${account.equity?.toFixed(2)}` },
              { label: 'Margin', value: `$${account.margin?.toFixed(2)}` },
              { label: 'Free Margin', value: `$${account.free_margin?.toFixed(2)}` },
            ].map(({ label, value }) => (
              <div key={label} className="bg-dark-700 rounded-lg p-3">
                <div className="text-gray-400 text-xs">{label}</div>
                <div className="font-medium text-white">{value}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
