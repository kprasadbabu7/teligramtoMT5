import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { setSignalSL } from '../api'

export default function SLPromptModal({ signal, onClose }) {
  const [points, setPoints] = useState('')
  const qc = useQueryClient()

  const { mutate, isPending } = useMutation({
    mutationFn: () => setSignalSL(signal.id, parseFloat(points)),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['signals'] })
      qc.invalidateQueries({ queryKey: ['trades'] })
      onClose()
    },
  })

  const pts = parseFloat(points)
  const slPrice =
    !isNaN(pts) && pts > 0 && signal.entry_price
      ? signal.action === 'BUY'
        ? (signal.entry_price - pts).toFixed(2)
        : (signal.entry_price + pts).toFixed(2)
      : null

  return (
    <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4">
      <div className="bg-dark-800 border border-dark-500 rounded-xl p-6 w-full max-w-sm shadow-2xl">
        <div className="flex items-center gap-2 mb-1">
          <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
          <h3 className="text-white font-bold text-base">Stop Loss Required</h3>
        </div>
        <p className="text-gray-400 text-xs mb-4">
          Signal received without SL — enter distance in points to execute
        </p>

        <div className="bg-dark-700 rounded-lg p-3 mb-4 text-sm space-y-1.5">
          <div className="flex justify-between">
            <span className="text-gray-400">Symbol</span>
            <span className="font-mono text-white">{signal.symbol}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-400">Direction</span>
            <span className={signal.action === 'BUY' ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
              {signal.action}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-400">Entry</span>
            <span className="font-mono text-white">{signal.entry_price ?? '—'}</span>
          </div>
        </div>

        <label className="block text-xs text-gray-300 mb-1.5">SL distance (points from entry)</label>
        <input
          type="number"
          min="0"
          step="any"
          className="input w-full font-mono mb-1"
          placeholder="e.g. 14"
          value={points}
          onChange={e => setPoints(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && slPrice && mutate()}
          autoFocus
        />
        {slPrice ? (
          <p className="text-xs text-gray-400 mb-4">
            SL will be set at{' '}
            <span className="font-mono font-bold text-rose-400">{slPrice}</span>
            {' '}({signal.action === 'BUY' ? 'below' : 'above'} entry)
          </p>
        ) : (
          <div className="mb-4" />
        )}

        <div className="flex gap-2">
          <button
            onClick={() => mutate()}
            disabled={!slPrice || isPending}
            className="btn-primary flex-1 text-sm"
          >
            {isPending ? 'Executing...' : 'Set SL & Execute'}
          </button>
          <button onClick={onClose} className="btn-ghost px-4 text-sm">
            Skip
          </button>
        </div>
      </div>
    </div>
  )
}
