import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getChannels, createChannel, updateChannel, toggleChannel, deleteChannel, getMT5Account, connectMT5 } from '../api'
import { Plus, Trash2, Power, RefreshCw, AlertCircle, CheckCircle, TrendingUp } from 'lucide-react'

function ChannelModal({ onClose, onSave, isSaving, saveError }) {
  const [form, setForm] = useState({
    name: 'GOLD VIP SIGNALS',
    telegram_id: 'GOLDVIPSIGNALSTEAM219',
    username: 'GOLDVIPSIGNALSTEAM219',
    lot_size: 0.01,
    risk_percent: 1.0,
    use_tp1_only: false,
    trailing_sl: false,
    max_trades: 5,
    allowed_symbols: '',
    symbol_overrides: 'XAUUSD=GOLD',
    kw_entry: '',
    kw_tp1: '',
    kw_tp2: '',
    kw_tp3: '',
    kw_tp4: '',
    kw_tp5: '',
    kw_sl: '',
  })
  const [showKeywords, setShowKeywords] = useState(false)

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  // Auto-extract username from t.me URL
  const handleTelegramId = (val) => {
    const match = val.match(/t\.me\/([^\s/]+)/)
    if (match) {
      set('telegram_id', match[1])
      set('username', match[1])
      if (!form.name || form.name === 'GOLD VIP SIGNALS') set('name', match[1])
    } else {
      set('telegram_id', val.replace('@', '').trim())
    }
  }

  return (
    <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4 overflow-y-auto">
      <div className="bg-dark-800 border border-dark-600 rounded-xl w-full max-w-lg my-auto">
        <div className="p-6 overflow-y-auto max-h-[85vh] flex flex-col">
        <h3 className="text-white font-semibold mb-1">Add Telegram Channel</h3>
        <p className="text-xs text-gray-500 mb-4">Paste the channel link or username — signals will auto-trade on MT5</p>

        {saveError && (
          <div className="flex items-center gap-2 bg-rose-500/10 border border-rose-500/30 rounded-lg px-3 py-2 mb-4 text-rose-400 text-sm">
            <AlertCircle size={14} />
            {saveError}
          </div>
        )}

        <div className="space-y-3">
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Channel Name</label>
            <input className="input" placeholder="GOLD VIP SIGNALS" value={form.name}
              onChange={e => set('name', e.target.value)} />
          </div>

          <div>
            <label className="text-xs text-gray-400 mb-1 block">Telegram Link or Username</label>
            <input
              className="input"
              placeholder="https://t.me/GOLDVIPSIGNALSTEAM219  or  GOLDVIPSIGNALSTEAM219"
              value={form.telegram_id}
              onChange={e => handleTelegramId(e.target.value)}
            />
            <p className="text-xs text-gray-500 mt-1">
              Paste the full t.me link or just the username. For private channels, paste the numeric ID (e.g. -100123456789).
            </p>
          </div>

          <div>
            <label className="text-xs text-gray-400 mb-1 block">
              Symbol Overrides
              <span className="ml-2 text-gray-600">(parsed symbol = broker symbol)</span>
            </label>
            <input
              className="input font-mono text-sm"
              placeholder="XAUUSD=GOLD,XAGUSD=SILVER"
              value={form.symbol_overrides}
              onChange={e => set('symbol_overrides', e.target.value)}
            />
            <p className="text-xs text-gray-500 mt-1">
              XM Global uses <code className="text-amber-400">GOLD</code> — so set <code className="text-amber-400">XAUUSD=GOLD</code>
            </p>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Lot Size per Trade</label>
              <input type="number" step="0.01" min="0.01" className="input" value={form.lot_size}
                onChange={e => set('lot_size', parseFloat(e.target.value))} />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Max Open Trades</label>
              <input type="number" min="1" className="input" value={form.max_trades}
                onChange={e => set('max_trades', parseInt(e.target.value))} />
            </div>
          </div>

          <label className="flex items-center gap-2 text-sm text-gray-300 cursor-pointer">
            <input type="checkbox" checked={form.use_tp1_only}
              onChange={e => set('use_tp1_only', e.target.checked)} />
            Use TP1 only (one trade per signal instead of splitting across all TPs)
          </label>

          <label className="flex items-center gap-2 text-sm text-gray-300 cursor-pointer">
            <input type="checkbox" checked={form.trailing_sl}
              onChange={e => set('trailing_sl', e.target.checked)} />
            <span>
              Smart Trailing SL
              <span className="ml-1 text-xs text-gray-500">— SL moves to entry when TP1 hit, then TP1 when TP2 hit, etc.</span>
            </span>
          </label>
        </div>

        {/* Signal Keyword Config */}
        <div className="border border-dark-600 rounded-lg overflow-hidden">
          <button
            type="button"
            onClick={() => setShowKeywords(v => !v)}
            className="w-full flex items-center justify-between px-3 py-2 text-sm text-gray-300 hover:bg-dark-700 transition-colors"
          >
            <span className="font-medium">Signal Keywords <span className="text-xs text-gray-500 font-normal">(optional — configure if channel uses non-standard labels)</span></span>
            <span className="text-gray-500 text-xs">{showKeywords ? '▲ hide' : '▼ expand'}</span>
          </button>
          {showKeywords && (
            <div className="px-3 pb-3 space-y-2 bg-dark-800/50">
              <p className="text-xs text-gray-500 pt-2">
                Leave blank to use defaults. Example: if channel writes <code className="text-amber-400">Target 1:</code> instead of <code className="text-amber-400">TP1</code>, enter <code className="text-amber-400">Target 1</code> in the TP1 field.
              </p>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Entry Point keyword</label>
                  <input className="input text-sm" placeholder="default: BUY/SELL NOW" value={form.kw_entry}
                    onChange={e => set('kw_entry', e.target.value)} />
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">SL keyword</label>
                  <input className="input text-sm" placeholder="default: SL" value={form.kw_sl}
                    onChange={e => set('kw_sl', e.target.value)} />
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Target Price 1 keyword</label>
                  <input className="input text-sm" placeholder="default: TP1" value={form.kw_tp1}
                    onChange={e => set('kw_tp1', e.target.value)} />
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Target Price 2 keyword</label>
                  <input className="input text-sm" placeholder="default: TP2" value={form.kw_tp2}
                    onChange={e => set('kw_tp2', e.target.value)} />
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Target Price 3 keyword</label>
                  <input className="input text-sm" placeholder="default: TP3" value={form.kw_tp3}
                    onChange={e => set('kw_tp3', e.target.value)} />
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Target Price 4 keyword</label>
                  <input className="input text-sm" placeholder="default: TP4" value={form.kw_tp4}
                    onChange={e => set('kw_tp4', e.target.value)} />
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Target Price 5 keyword</label>
                  <input className="input text-sm" placeholder="default: TP5" value={form.kw_tp5}
                    onChange={e => set('kw_tp5', e.target.value)} />
                </div>
              </div>
            </div>
          )}
        </div>

        <div className="flex gap-3 mt-5 sticky bottom-0 bg-dark-800 pt-3 pb-1">
          <button onClick={onClose} className="btn-ghost flex-1">Cancel</button>
          <button
            onClick={() => onSave(form)}
            disabled={isSaving || !form.name || !form.telegram_id}
            className="btn-primary flex-1"
          >
            {isSaving ? 'Adding...' : 'Add Channel'}
          </button>
        </div>
        </div>
      </div>
    </div>
  )
}

export default function Settings() {
  const qc = useQueryClient()
  const [showModal, setShowModal] = useState(false)
  const [saveError, setSaveError] = useState('')
  const [successMsg, setSuccessMsg] = useState('')

  const { data: channels = [] } = useQuery({ queryKey: ['channels'], queryFn: getChannels })
  const { data: mt5 } = useQuery({ queryKey: ['mt5-account'], queryFn: getMT5Account })

  const { mutate: addChannel, isPending: isSaving } = useMutation({
    mutationFn: createChannel,
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: ['channels'] })
      setShowModal(false)
      setSaveError('')
      setSuccessMsg(`Channel "${data.name}" added and monitoring started!`)
      setTimeout(() => setSuccessMsg(''), 4000)
    },
    onError: (err) => {
      const msg = err?.response?.data?.detail || err?.message || 'Failed to add channel'
      setSaveError(msg)
    },
  })

  const { mutate: toggle } = useMutation({
    mutationFn: toggleChannel,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['channels'] }),
  })

  const { mutate: patchChannel } = useMutation({
    mutationFn: ({ id, data }) => updateChannel(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['channels'] }),
  })

  const toggleTrailingSL = (ch) => {
    patchChannel({ id: ch.id, data: { ...ch, trailing_sl: !ch.trailing_sl } })
  }

  const { mutate: remove } = useMutation({
    mutationFn: deleteChannel,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['channels'] }),
  })

  const { mutate: reconnectMT5 } = useMutation({
    mutationFn: connectMT5,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['mt5-account'] }),
  })

  const openModal = () => { setSaveError(''); setShowModal(true) }

  return (
    <div className="p-6 space-y-6">
      {showModal && (
        <ChannelModal
          onClose={() => setShowModal(false)}
          onSave={addChannel}
          isSaving={isSaving}
          saveError={saveError}
        />
      )}

      <div>
        <h1 className="text-xl font-bold text-white">Settings</h1>
        <p className="text-gray-400 text-sm">Configure Telegram channels, MT5, and risk management</p>
      </div>

      {successMsg && (
        <div className="flex items-center gap-2 bg-emerald-500/10 border border-emerald-500/30 rounded-lg px-4 py-3 text-emerald-400 text-sm">
          <CheckCircle size={16} /> {successMsg}
        </div>
      )}

      {/* MT5 Status */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-semibold text-white">MetaTrader 5 — XM Global</h2>
          <button onClick={() => reconnectMT5()} className="btn-ghost text-sm flex items-center gap-2">
            <RefreshCw size={14} /> Reconnect
          </button>
        </div>
        <div className="flex items-center gap-3 mb-3">
          <span className={`w-3 h-3 rounded-full ${mt5?.connected ? 'bg-emerald-400' : 'bg-rose-400'}`} />
          <span className="text-sm text-gray-300">
            {mt5?.connected
              ? `Connected — ${mt5.name} (${mt5.login}) · $${mt5.balance?.toFixed(2)} · 1:${mt5.leverage}`
              : 'Not connected — make sure MT5 terminal is open'}
          </span>
        </div>
        {mt5?.connected && (
          <div className="grid grid-cols-4 gap-3 text-xs">
            {[
              { label: 'Balance', value: `$${mt5.balance?.toFixed(2)}` },
              { label: 'Equity', value: `$${mt5.equity?.toFixed(2)}` },
              { label: 'Free Margin', value: `$${mt5.free_margin?.toFixed(2)}` },
              { label: 'P&L', value: `${mt5.profit >= 0 ? '+' : ''}$${mt5.profit?.toFixed(2)}`, green: mt5.profit >= 0 },
            ].map(({ label, value, green }) => (
              <div key={label} className="bg-dark-700 rounded-lg p-2">
                <div className="text-gray-400">{label}</div>
                <div className={`font-bold ${green === false ? 'text-rose-400' : green ? 'text-emerald-400' : 'text-white'}`}>{value}</div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Channels */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="font-semibold text-white">Monitored Telegram Channels</h2>
            <p className="text-xs text-gray-500 mt-0.5">Signals from these channels are auto-traded on MT5</p>
          </div>
          <button onClick={openModal} className="btn-primary text-sm flex items-center gap-2">
            <Plus size={14} /> Add Channel
          </button>
        </div>

        {channels.length === 0 ? (
          <div className="text-center py-10">
            <div className="text-4xl mb-3">📢</div>
            <div className="text-sm text-gray-400 mb-1">No channels yet</div>
            <div className="text-xs text-gray-500">Click "Add Channel" to add GOLDVIPSIGNALSTEAM219</div>
          </div>
        ) : (
          <div className="space-y-3">
            {channels.map(ch => (
              <div key={ch.id} className="bg-dark-700 rounded-xl px-4 py-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className={`w-2 h-2 rounded-full ${ch.is_active ? 'bg-emerald-400' : 'bg-gray-500'}`} />
                    <span className="font-medium text-white">{ch.name}</span>
                    <span className="text-xs text-gray-500">@{ch.telegram_id}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => toggleTrailingSL(ch)}
                      className={`p-1.5 rounded-lg transition-colors flex items-center gap-1 text-xs font-medium ${
                        ch.trailing_sl
                          ? 'bg-brand-600/20 text-brand-400 hover:bg-brand-600/30'
                          : 'bg-dark-600 text-gray-500 hover:bg-dark-500'
                      }`}
                      title={ch.trailing_sl ? 'Trailing SL: ON — click to disable' : 'Trailing SL: OFF — click to enable'}
                    >
                      <TrendingUp size={12} />
                      Trail
                    </button>
                    <button
                      onClick={() => toggle(ch.id)}
                      className={`p-1.5 rounded-lg transition-colors ${
                        ch.is_active
                          ? 'bg-emerald-500/20 text-emerald-400 hover:bg-emerald-500/30'
                          : 'bg-dark-600 text-gray-500 hover:bg-dark-500'
                      }`}
                      title={ch.is_active ? 'Disable' : 'Enable'}
                    >
                      <Power size={14} />
                    </button>
                    <button
                      onClick={() => { if (confirm(`Remove ${ch.name}?`)) remove(ch.id) }}
                      className="p-1.5 rounded-lg bg-dark-600 text-gray-500 hover:text-rose-400 transition-colors"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
                <div className="mt-2 flex flex-wrap gap-2 text-xs">
                  <span className="bg-dark-600 text-gray-300 px-2 py-0.5 rounded">
                    Lot: {ch.lot_size}
                  </span>
                  <span className="bg-dark-600 text-gray-300 px-2 py-0.5 rounded">
                    {ch.use_tp1_only ? 'TP1 only' : 'All TPs'}
                  </span>
                  {ch.symbol_overrides && (
                    <span className="bg-amber-500/10 text-amber-400 px-2 py-0.5 rounded font-mono">
                      {ch.symbol_overrides}
                    </span>
                  )}
                  {ch.trailing_sl && (
                    <span className="bg-brand-600/20 text-brand-400 px-2 py-0.5 rounded flex items-center gap-1">
                      <TrendingUp size={10} /> Trailing SL
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* How to find channel ID */}
      <div className="card">
        <h2 className="font-semibold text-white mb-3">How to get a Private Channel ID</h2>
        <ol className="text-sm text-gray-400 space-y-2 list-decimal list-inside">
          <li>For <span className="text-brand-400">public channels</span> (like @GOLDVIPSIGNALSTEAM219) — just paste the username or t.me link</li>
          <li>For <span className="text-brand-400">private channels</span> — forward any message from it to <span className="text-gray-200">@userinfobot</span> on Telegram to get the numeric ID</li>
          <li>Enter the numeric ID (e.g. <code className="text-gray-200">-1001234567890</code>) in the Telegram ID field</li>
          <li>Symbol overrides: XM Global uses <code className="text-amber-400">GOLD</code>, so set <code className="text-amber-400">XAUUSD=GOLD</code></li>
        </ol>
      </div>
    </div>
  )
}
