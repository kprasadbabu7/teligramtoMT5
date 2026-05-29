import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { getChannels, getChannelHistory } from '../api'
import { Search, CheckCircle, XCircle, ChevronDown, ChevronUp } from 'lucide-react'

function MessageRow({ msg }) {
  const [expanded, setExpanded] = useState(false)

  return (
    <div className={`border rounded-lg p-3 text-sm transition-colors ${
      msg.parsed_ok ? 'border-emerald-500/30 bg-emerald-500/5' : 'border-dark-600 bg-dark-800'
    }`}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-2 min-w-0">
          {msg.parsed_ok
            ? <CheckCircle size={14} className="text-emerald-400 mt-0.5 shrink-0" />
            : <XCircle size={14} className="text-gray-600 mt-0.5 shrink-0" />}
          <div className="min-w-0">
            <div className="text-gray-300 text-xs truncate font-mono">
              {msg.text.split('\n')[0]}
            </div>
            {msg.parsed_ok && (
              <div className="flex flex-wrap gap-2 mt-1">
                <span className={`text-xs font-bold ${msg.action === 'BUY' ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {msg.action}
                </span>
                <span className="text-xs text-white">{msg.symbol}</span>
                {msg.entry_price && <span className="text-xs text-gray-400">@ {msg.entry_price}</span>}
                {msg.sl        && <span className="text-xs text-orange-400">SL {msg.sl}</span>}
                {msg.tp1       && <span className="text-xs text-brand-400">TP1 {msg.tp1}</span>}
                {msg.tp2       && <span className="text-xs text-brand-400">TP2 {msg.tp2}</span>}
                {msg.tp3       && <span className="text-xs text-brand-400">TP3 {msg.tp3}</span>}
              </div>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <span className="text-xs text-gray-500">#{msg.id}</span>
          <span className="text-xs text-gray-500">{msg.date ? new Date(msg.date).toLocaleTimeString() : ''}</span>
          <button onClick={() => setExpanded(v => !v)} className="text-gray-500 hover:text-gray-300">
            {expanded ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
          </button>
        </div>
      </div>

      {expanded && (
        <pre className="mt-2 text-xs text-gray-400 bg-dark-900 rounded p-2 whitespace-pre-wrap font-mono border border-dark-600">
          {msg.text}
        </pre>
      )}
    </div>
  )
}

export default function History() {
  const [channel, setChannel] = useState('GOLDVIPSIGNALSTEAM219')
  const [limit, setLimit] = useState(100)
  const [filter, setFilter] = useState('all')
  const [search, setSearch] = useState('')

  const { data: channels = [] } = useQuery({ queryKey: ['channels'], queryFn: getChannels })

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['channel-history', channel, limit],
    queryFn: () => getChannelHistory(channel, limit),
    enabled: !!channel,
    retry: false,
  })

  const messages = (data?.messages || []).filter(m => {
    if (filter === 'signals' && !m.parsed_ok) return false
    if (filter === 'other'   &&  m.parsed_ok) return false
    if (search && !m.text.toLowerCase().includes(search.toLowerCase())) return false
    return true
  })

  const signalCount = (data?.messages || []).filter(m => m.parsed_ok).length

  return (
    <div className="p-6 space-y-4">
      <div>
        <h1 className="text-xl font-bold text-white">Channel History</h1>
        <p className="text-gray-400 text-sm">Read past messages from any Telegram channel</p>
      </div>

      {/* Controls */}
      <div className="card space-y-3">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Channel username or ID</label>
            <input
              className="input w-full font-mono text-sm"
              placeholder="GOLDVIPSIGNALSTEAM219"
              value={channel}
              onChange={e => setChannel(e.target.value)}
            />
          </div>
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Or pick from configured channels</label>
            <select className="input w-full text-sm" onChange={e => e.target.value && setChannel(e.target.value)}>
              <option value="">— select —</option>
              {channels.map(c => (
                <option key={c.id} value={c.username || c.telegram_id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Messages to fetch</label>
            <select className="input w-full text-sm" value={limit} onChange={e => setLimit(+e.target.value)}>
              <option value={50}>50 messages</option>
              <option value={100}>100 messages</option>
              <option value={200}>200 messages</option>
              <option value={500}>500 messages</option>
            </select>
          </div>
        </div>
        <button
          onClick={() => refetch()}
          disabled={isLoading || !channel}
          className="btn-primary text-sm"
        >
          {isLoading ? 'Fetching...' : 'Fetch Messages'}
        </button>
      </div>

      {error && (
        <div className="bg-rose-500/10 border border-rose-500/30 rounded-lg p-3 text-sm text-rose-400">
          {error.response?.data?.detail || error.message}
        </div>
      )}

      {data && (
        <>
          {/* Stats */}
          <div className="flex items-center gap-4 text-sm">
            <span className="text-gray-400">
              <span className="text-white font-medium">{data.count}</span> messages fetched
            </span>
            <span className="text-emerald-400">
              <span className="font-medium">{signalCount}</span> signals detected
            </span>
            <span className="text-gray-500">
              <span className="font-medium">{data.count - signalCount}</span> non-signal
            </span>
          </div>

          {/* Filters */}
          <div className="flex items-center gap-3">
            <div className="flex gap-1">
              {[['all','All'],['signals','Signals only'],['other','Non-signal']].map(([v,l]) => (
                <button key={v} onClick={() => setFilter(v)}
                  className={`text-xs px-3 py-1 rounded-full transition-colors ${
                    filter === v ? 'bg-brand-500 text-white' : 'bg-dark-700 text-gray-400 hover:text-white'
                  }`}>
                  {l}
                </button>
              ))}
            </div>
            <div className="relative flex-1 max-w-xs">
              <Search size={12} className="absolute left-2.5 top-2 text-gray-500" />
              <input className="input w-full pl-7 text-xs" placeholder="Search messages..."
                value={search} onChange={e => setSearch(e.target.value)} />
            </div>
          </div>

          {/* Messages */}
          <div className="space-y-2">
            {messages.length === 0 ? (
              <div className="text-center text-gray-500 py-8">No messages match the filter</div>
            ) : (
              messages.map(m => <MessageRow key={m.id} msg={m} />)
            )}
          </div>
        </>
      )}
    </div>
  )
}
