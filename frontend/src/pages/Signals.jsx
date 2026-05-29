import { useState } from 'react'
import { useQuery, useQueryClient, useMutation } from '@tanstack/react-query'
import { getSignals, postManualSignal, getChannels } from '../api'
import { useWebSocket } from '../hooks/useWebSocket'
import SignalCard from '../components/SignalCard'
import { Send, RefreshCw } from 'lucide-react'

const SAMPLE = `GOLD BUY NOW 4560

TP1 4564
TP2 4568
TP3 4572
TP4 4576
TP5 4580

SL 4547`

export default function Signals() {
  const qc = useQueryClient()
  const [text, setText] = useState('')
  const [autoExecute, setAutoExecute] = useState(true)
  const [filter, setFilter] = useState('all')
  const [channelFilter, setChannelFilter] = useState(null)
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')

  const { data: channels = [] } = useQuery({ queryKey: ['channels'], queryFn: getChannels })
  const { data: signals = [], isLoading } = useQuery({
    queryKey: ['signals', 100, channelFilter, startDate, endDate],
    queryFn: () => getSignals(100, channelFilter, startDate || undefined, endDate ? endDate + 'T23:59:59' : undefined),
    refetchInterval: 15000,
  })

  useWebSocket((event) => {
    if (event === 'new_signal' || event === 'signal_executed') {
      qc.invalidateQueries({ queryKey: ['signals'] })
    }
  })

  const { mutate: sendSignal, isPending } = useMutation({
    mutationFn: () => postManualSignal(text, autoExecute),
    onSuccess: () => {
      setText('')
      qc.invalidateQueries({ queryKey: ['signals'] })
    },
  })

  const filtered = signals.filter(s => filter === 'all' || s.status === filter)

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-white">Signals</h1>
          <p className="text-gray-400 text-sm">All signals received from Telegram channels</p>
        </div>
        <button onClick={() => qc.invalidateQueries({ queryKey: ['signals'] })} className="btn-ghost flex items-center gap-2 text-sm">
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {/* Manual signal tester */}
      <div className="card">
        <h2 className="font-semibold text-white mb-3">Test Signal Parser</h2>
        <p className="text-xs text-gray-400 mb-3">Paste a raw Telegram signal to test parsing and optionally execute on MT5</p>
        <textarea
          className="input font-mono text-sm mb-3"
          rows={7}
          placeholder={SAMPLE}
          value={text}
          onChange={e => setText(e.target.value)}
        />
        <div className="flex items-center gap-4">
          <label className="flex items-center gap-2 text-sm text-gray-300 cursor-pointer">
            <input
              type="checkbox"
              className="rounded"
              checked={autoExecute}
              onChange={e => setAutoExecute(e.target.checked)}
            />
            Auto-execute trade on MT5
          </label>
          <button
            onClick={() => sendSignal()}
            disabled={!text.trim() || isPending}
            className="btn-primary flex items-center gap-2 text-sm ml-auto"
          >
            <Send size={14} />
            {isPending ? 'Sending...' : 'Parse & Send'}
          </button>
          <button onClick={() => setText(SAMPLE)} className="btn-ghost text-sm">
            Load Sample
          </button>
        </div>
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

      {/* Channel filter */}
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

      {/* Filter tabs */}
      <div className="flex gap-2">
        {['all', 'pending', 'needs_sl', 'executed', 'failed', 'skipped'].map(f => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
              filter === f ? 'bg-brand-600 text-white' : 'bg-dark-700 text-gray-400 hover:text-gray-200'
            }`}
          >
            {f.charAt(0).toUpperCase() + f.slice(1)}
            <span className="ml-1.5 text-xs opacity-60">
              {f === 'all' ? signals.length : signals.filter(s => s.status === f).length}
            </span>
          </button>
        ))}
      </div>

      {/* Signals grid */}
      {isLoading ? (
        <div className="text-center text-gray-500 py-12">Loading signals...</div>
      ) : filtered.length === 0 ? (
        <div className="text-center text-gray-500 py-12">
          <div className="text-4xl mb-3">📡</div>
          <div>No signals yet. Add Telegram channels in Settings.</div>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {filtered.map(s => <SignalCard key={s.id} signal={s} />)}
        </div>
      )}
    </div>
  )
}
