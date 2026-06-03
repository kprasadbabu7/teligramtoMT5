import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getChannels, createChannel, updateChannel, deleteChannel } from '../api'
import { Plus, Pencil, Trash2, XCircle } from 'lucide-react'

const EMPTY = {
  name: '', telegram_id: '', username: '',
  is_active: true, lot_size: 0.01, trailing_sl: false,
  trailing_sl_version: 'new',
  use_tp1_only: false, max_tps: 5, default_sl_pips: 0,
  allowed_symbols: '', symbol_overrides: '',
  kw_entry: '', kw_tp1: '', kw_tp2: '',
  kw_tp3: '', kw_tp4: '', kw_tp5: '', kw_sl: '',
}

function Toggle({ checked, onChange, disabled }) {
  return (
    <button
      type="button"
      disabled={disabled}
      onClick={() => onChange(!checked)}
      className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 focus:outline-none
        ${checked ? 'bg-emerald-500' : 'bg-gray-600'}
        ${disabled ? 'opacity-50 cursor-not-allowed' : ''}`}
    >
      <span
        className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow transition duration-200
          ${checked ? 'translate-x-5' : 'translate-x-0'}`}
      />
    </button>
  )
}

function ChannelModal({ initial, onClose, onSave, saving }) {
  const [form, setForm] = useState(initial
    ? { ...EMPTY, ...initial }   // EMPTY fills missing fields (e.g. trailing_sl_version) before spreading saved data
    : { ...EMPTY }
  )
  const [showKw, setShowKw] = useState(false)
  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
      <div className="bg-dark-800 border border-dark-600 rounded-xl w-full max-w-lg max-h-[90vh] overflow-y-auto">
        <div className="p-5 border-b border-dark-600 flex items-center justify-between">
          <h3 className="font-semibold text-white">{initial ? 'Edit Channel' : 'Add Channel'}</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-white"><XCircle size={18} /></button>
        </div>
        <div className="p-5 space-y-4">
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Channel Name</label>
            <input className="input w-full" placeholder="Gold VIP Signals" value={form.name}
              onChange={e => set('name', e.target.value)} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Telegram ID or Username</label>
              <input className="input w-full" placeholder="GOLDVIPSIGNALSTEAM219"
                value={form.telegram_id} onChange={e => set('telegram_id', e.target.value)} />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Username (optional)</label>
              <input className="input w-full" placeholder="GOLDVIPSIGNALSTEAM219"
                value={form.username} onChange={e => set('username', e.target.value)} />
            </div>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Lot Size</label>
              <input type="number" step="0.01" className="input w-full" value={form.lot_size}
                onChange={e => set('lot_size', parseFloat(e.target.value) || 0.01)} />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Max TPs</label>
              <input type="number" className="input w-full" value={form.max_tps}
                onChange={e => set('max_tps', parseInt(e.target.value) || 5)} />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">
                Default SL (pips)
                <span className="ml-1 text-gray-500">if no SL in signal</span>
              </label>
              <input type="number" step="1" min="0" className="input w-full" value={form.default_sl_pips}
                placeholder="e.g. 100"
                onChange={e => set('default_sl_pips', parseFloat(e.target.value) || 0)} />
            </div>
          </div>
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Symbol Override (e.g. XAUUSD=GOLD)</label>
            <input className="input w-full" placeholder="XAUUSD=GOLD,BTCUSD=BTCUSD+"
              value={form.symbol_overrides} onChange={e => set('symbol_overrides', e.target.value)} />
          </div>
          {/* Trailing SL toggle + version selector */}
          <div className="rounded-lg border border-dark-600 p-3 space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-sm font-medium text-white">Trailing Stop Loss</span>
                <p className="text-xs text-gray-500 mt-0.5">
                  {form.trailing_sl ? 'Enabled — select version below' : 'Disabled — use default SL from signal'}
                </p>
              </div>
              <Toggle checked={form.trailing_sl} onChange={v => set('trailing_sl', v)} />
            </div>

            {form.trailing_sl && (
              <div className="border-t border-dark-600 pt-3 space-y-2">
                {[
                  {
                    value: 'new',
                    label: 'New Version',
                    desc: 'Staged SL steps + runner position with auto-trailing after last TP',
                  },
                  {
                    value: 'old',
                    label: 'Old Version',
                    desc: 'Simple SL step: TP1→entry, TP2→TP1, TP3→TP2 … no runner trailing',
                  },
                ].map(({ value, label, desc }) => (
                  <label
                    key={value}
                    className={`flex items-start gap-3 p-2.5 rounded-lg cursor-pointer border transition-colors
                      ${form.trailing_sl_version === value
                        ? 'border-brand-500 bg-brand-500/10'
                        : 'border-dark-600 hover:border-dark-500'}`}
                  >
                    <input
                      type="radio"
                      name="trailing_sl_version"
                      value={value}
                      checked={form.trailing_sl_version === value}
                      onChange={() => set('trailing_sl_version', value)}
                      className="mt-0.5 accent-indigo-500"
                    />
                    <div>
                      <div className="text-sm font-medium text-white">{label}</div>
                      <div className="text-xs text-gray-400 mt-0.5">{desc}</div>
                    </div>
                  </label>
                ))}
              </div>
            )}
          </div>

          <div className="flex gap-6 flex-wrap">
            <label className="flex items-center gap-2 text-sm text-gray-300 cursor-pointer">
              <input type="checkbox" checked={form.use_tp1_only} onChange={e => set('use_tp1_only', e.target.checked)} />
              TP1 Only
            </label>
            <label className="flex items-center gap-2 text-sm text-gray-300 cursor-pointer">
              <Toggle checked={form.is_active} onChange={v => set('is_active', v)} />
              <span className={form.is_active ? 'text-emerald-400' : 'text-gray-500'}>
                {form.is_active ? 'Active' : 'Paused'}
              </span>
            </label>
          </div>

          <button onClick={() => setShowKw(v => !v)} className="text-xs text-brand-400 hover:text-brand-300">
            {showKw ? '▲ Hide' : '▼ Show'} custom keyword overrides
          </button>
          {showKw && (
            <div className="grid grid-cols-2 gap-3 pt-1">
              {[['kw_entry','Entry keyword'],['kw_tp1','TP1 keyword'],['kw_tp2','TP2 keyword'],
                ['kw_tp3','TP3 keyword'],['kw_tp4','TP4 keyword'],['kw_tp5','TP5 keyword'],['kw_sl','SL keyword']].map(([k, lbl]) => (
                <div key={k}>
                  <label className="text-xs text-gray-400 mb-1 block">{lbl}</label>
                  <input className="input w-full text-sm" placeholder="auto-detect"
                    value={form[k]} onChange={e => set(k, e.target.value)} />
                </div>
              ))}
            </div>
          )}
        </div>
        <div className="p-5 border-t border-dark-600 flex justify-end gap-3">
          <button onClick={onClose} className="btn-ghost text-sm">Cancel</button>
          <button onClick={() => onSave(form)} disabled={saving || !form.name || !form.telegram_id}
            className="btn-primary text-sm">
            {saving ? 'Saving...' : 'Save Channel'}
          </button>
        </div>
      </div>
    </div>
  )
}

export default function Settings() {
  const qc = useQueryClient()
  const [modal, setModal] = useState(null)
  const [togglingId, setTogglingId] = useState(null)

  const { data: channels = [], isLoading } = useQuery({ queryKey: ['channels'], queryFn: getChannels })

  const { mutate: save, isPending: saving } = useMutation({
    mutationFn: (form) => modal.id
      ? updateChannel(modal.id, form)
      : createChannel(form),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['channels'] }); setModal(null) },
  })

  const { mutate: toggle } = useMutation({
    mutationFn: ({ id, ch }) => updateChannel(id, { ...ch, is_active: !ch.is_active }),
    onMutate: ({ id }) => setTogglingId(id),
    onSettled: () => setTogglingId(null),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['channels'] }),
  })

  const { mutate: remove } = useMutation({
    mutationFn: deleteChannel,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['channels'] }),
  })

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-white">Settings</h1>
          <p className="text-gray-400 text-sm">Manage Telegram channels to monitor</p>
        </div>
        <button onClick={() => setModal({})} className="btn-primary flex items-center gap-2 text-sm">
          <Plus size={14} /> Add Channel
        </button>
      </div>

      {isLoading ? (
        <div className="text-center text-gray-500 py-12">Loading...</div>
      ) : channels.length === 0 ? (
        <div className="card text-center py-16">
          <div className="text-4xl mb-3">📡</div>
          <div className="text-white font-medium mb-1">No channels yet</div>
          <div className="text-gray-400 text-sm mb-4">Add a Telegram channel to start monitoring signals</div>
          <button onClick={() => setModal({})} className="btn-primary text-sm">Add First Channel</button>
        </div>
      ) : (
        <div className="space-y-3">
          {channels.map(ch => (
            <div key={ch.id} className="card flex items-center justify-between gap-4">
              <div className="flex items-center gap-3 min-w-0">
                <span className={`w-2.5 h-2.5 rounded-full shrink-0 ${ch.is_active ? 'bg-emerald-400' : 'bg-gray-600'}`} />
                <div className="min-w-0">
                  <div className="font-medium text-white truncate">{ch.name}</div>
                  <div className="text-xs text-gray-400 font-mono">
                    @{ch.username || ch.telegram_id} · {ch.lot_size} lot
                    {ch.trailing_sl && (
                      <span className="ml-2 text-brand-400">
                        · Trailing SL {ch.trailing_sl_version === 'old' ? '(old)' : '(new)'}
                      </span>
                    )}
                    {ch.use_tp1_only && <span className="ml-2 text-amber-400">· TP1 only</span>}
                    {ch.default_sl_pips > 0 && <span className="ml-2 text-orange-400">· SL {ch.default_sl_pips}pip default</span>}
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-3 shrink-0">
                <div className="flex items-center gap-2">
                  <Toggle
                    checked={ch.is_active}
                    onChange={() => toggle({ id: ch.id, ch })}
                    disabled={togglingId === ch.id}
                  />
                  <span className={`text-xs font-medium w-12 ${ch.is_active ? 'text-emerald-400' : 'text-gray-500'}`}>
                    {togglingId === ch.id ? '...' : ch.is_active ? 'Active' : 'Paused'}
                  </span>
                </div>
                <button onClick={() => setModal(ch)} className="p-1.5 text-gray-400 hover:text-white rounded transition-colors">
                  <Pencil size={14} />
                </button>
                <button onClick={() => { if (confirm(`Delete "${ch.name}"?`)) remove(ch.id) }}
                  className="p-1.5 text-gray-400 hover:text-rose-400 rounded transition-colors">
                  <Trash2 size={14} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {modal !== null && (
        <ChannelModal
          initial={modal.id ? modal : null}
          onClose={() => setModal(null)}
          onSave={save}
          saving={saving}
        />
      )}
    </div>
  )
}
