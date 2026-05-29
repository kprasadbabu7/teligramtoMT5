import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getMT5Account, connectMT5, getTelegramStatus, connectTelegram, getSettings } from '../api'
import { Wifi, WifiOff, Save, RefreshCw } from 'lucide-react'

function StatusBadge({ connected, label }) {
  return (
    <span className={`flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full ${connected ? 'bg-emerald-500/20 text-emerald-400' : 'bg-gray-700 text-gray-400'}`}>
      {connected ? <Wifi size={11} /> : <WifiOff size={11} />}
      {connected ? 'Connected' : 'Offline'}
    </span>
  )
}

export default function Connections() {
  const qc = useQueryClient()

  const { data: mt5 } = useQuery({ queryKey: ['mt5-account'], queryFn: getMT5Account, refetchInterval: 10000 })
  const { data: tg } = useQuery({ queryKey: ['tg-status'], queryFn: getTelegramStatus, refetchInterval: 10000 })
  const { data: savedSettings } = useQuery({ queryKey: ['settings'], queryFn: getSettings })

  const [mt5Form, setMt5Form] = useState({ login: '', password: '', server: '' })
  const [tgForm, setTgForm] = useState({ api_id: '', api_hash: '', phone: '' })
  const [mt5Loaded, setMt5Loaded] = useState(false)
  const [tgLoaded, setTgLoaded] = useState(false)

  // Pre-fill forms from saved settings once loaded
  if (savedSettings && !mt5Loaded) {
    const m = savedSettings.mt5 || {}
    setMt5Form({ login: m.login || '', password: '', server: m.server || '' })
    setMt5Loaded(true)
  }
  if (savedSettings && !tgLoaded) {
    const t = savedSettings.telegram || {}
    setTgForm({ api_id: t.api_id || '', api_hash: t.api_hash || '', phone: t.phone || '' })
    setTgLoaded(true)
  }

  const { mutate: saveMT5, isPending: savingMT5, isSuccess: mt5Ok, error: mt5Err } = useMutation({
    mutationFn: () => connectMT5({ login: parseInt(mt5Form.login), password: mt5Form.password, server: mt5Form.server }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['mt5-account'] }),
  })

  const { mutate: saveTG, isPending: savingTG, isSuccess: tgOk } = useMutation({
    mutationFn: () => connectTelegram({ api_id: parseInt(tgForm.api_id), api_hash: tgForm.api_hash, phone: tgForm.phone }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['tg-status'] }) },
  })

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="text-xl font-bold text-white">Connections</h1>
        <p className="text-gray-400 text-sm">MT5 and Telegram credentials — saved to local file</p>
      </div>

      {/* MT5 */}
      <div className="card space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="font-semibold text-white">MetaTrader 5</h2>
            {mt5?.connected && (
              <p className="text-xs text-gray-400 mt-0.5">
                Account #{mt5.login} · {mt5.server} · Balance: ${mt5.balance?.toFixed(2)}
              </p>
            )}
          </div>
          <StatusBadge connected={mt5?.connected} />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Login (Account Number)</label>
            <input className="input w-full" type="number" placeholder="101403472"
              value={mt5Form.login} onChange={e => setMt5Form(f => ({ ...f, login: e.target.value }))} />
          </div>
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Password</label>
            <input className="input w-full" type="password" placeholder="••••••••"
              value={mt5Form.password} onChange={e => setMt5Form(f => ({ ...f, password: e.target.value }))} />
          </div>
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Server</label>
            <input className="input w-full" placeholder="XMGlobal-MT5 5"
              value={mt5Form.server} onChange={e => setMt5Form(f => ({ ...f, server: e.target.value }))} />
          </div>
        </div>

        {mt5Err && <p className="text-xs text-rose-400">{mt5Err.response?.data?.detail || 'Connection failed'}</p>}

        <div className="flex items-center gap-3">
          <button onClick={() => saveMT5()} disabled={savingMT5 || !mt5Form.login || !mt5Form.password || !mt5Form.server}
            className="btn-primary flex items-center gap-2 text-sm">
            {savingMT5 ? <RefreshCw size={13} className="animate-spin" /> : <Save size={13} />}
            {savingMT5 ? 'Connecting...' : 'Save & Connect'}
          </button>
          {mt5Ok && <span className="text-xs text-emerald-400">✓ Connected successfully</span>}
        </div>
      </div>

      {/* Telegram */}
      <div className="card space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="font-semibold text-white">Telegram</h2>
            {tg?.connected && (
              <p className="text-xs text-gray-400 mt-0.5">
                Monitoring {tg.monitored_channels} channel{tg.monitored_channels !== 1 ? 's' : ''}
              </p>
            )}
          </div>
          <StatusBadge connected={tg?.connected} />
        </div>

        <div className="bg-dark-700 rounded-lg p-3 text-xs text-gray-400 space-y-1">
          <p>Get your API credentials from <span className="text-brand-400 font-mono">my.telegram.org</span></p>
          <p>→ Log in → API development tools → Create application</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="text-xs text-gray-400 mb-1 block">API ID</label>
            <input className="input w-full" type="number" placeholder="12345678"
              value={tgForm.api_id} onChange={e => setTgForm(f => ({ ...f, api_id: e.target.value }))} />
          </div>
          <div>
            <label className="text-xs text-gray-400 mb-1 block">API Hash</label>
            <input className="input w-full" placeholder="abc123..."
              value={tgForm.api_hash} onChange={e => setTgForm(f => ({ ...f, api_hash: e.target.value }))} />
          </div>
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Phone Number</label>
            <input className="input w-full" placeholder="+919066322116"
              value={tgForm.phone} onChange={e => setTgForm(f => ({ ...f, phone: e.target.value }))} />
          </div>
        </div>

        <div className="bg-amber-500/10 border border-amber-500/30 rounded-lg p-3 text-xs text-amber-300">
          <strong>First time setup:</strong> After clicking Save & Connect, check the backend terminal — Telegram will ask for an OTP sent to your phone. Type it there and press Enter.
        </div>

        <div className="flex items-center gap-3">
          <button onClick={() => saveTG()} disabled={savingTG || !tgForm.api_id || !tgForm.api_hash || !tgForm.phone}
            className="btn-primary flex items-center gap-2 text-sm">
            {savingTG ? <RefreshCw size={13} className="animate-spin" /> : <Save size={13} />}
            {savingTG ? 'Connecting...' : 'Save & Connect'}
          </button>
          {tgOk && <span className="text-xs text-emerald-400">✓ Reconnecting...</span>}
        </div>
      </div>
    </div>
  )
}
