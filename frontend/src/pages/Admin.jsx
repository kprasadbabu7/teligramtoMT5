import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  getAdminPackages, createPackage, updatePackage, deletePackage,
  getAdminUsers, toggleUser,
  getAdminSubscriptions, assignSubscription, revokeSubscription,
} from '../api'
import { Package, Users, CreditCard, Plus, Trash2, ToggleLeft, ToggleRight, CheckCircle, XCircle } from 'lucide-react'

const TABS = [
  { id: 'packages', label: 'Packages', icon: Package },
  { id: 'users', label: 'Users', icon: Users },
  { id: 'subscriptions', label: 'Subscriptions', icon: CreditCard },
]

// ── Packages tab ───────────────────────────────────────────────────────────────
function PackagesTab() {
  const qc = useQueryClient()
  const { data: packages = [] } = useQuery({ queryKey: ['admin-packages'], queryFn: getAdminPackages })
  const [form, setForm] = useState({ name: '', description: '', days: 30, price: 0 })
  const [editId, setEditId] = useState(null)

  const saveMut = useMutation({
    mutationFn: (data) => editId ? updatePackage(editId, data) : createPackage(data),
    onSuccess: () => { qc.invalidateQueries(['admin-packages']); setForm({ name: '', description: '', days: 30, price: 0 }); setEditId(null) },
  })
  const delMut = useMutation({
    mutationFn: deletePackage,
    onSuccess: () => qc.invalidateQueries(['admin-packages']),
  })

  function startEdit(pkg) {
    setEditId(pkg.id)
    setForm({ name: pkg.name, description: pkg.description, days: pkg.days, price: pkg.price })
  }

  return (
    <div className="space-y-6">
      <div className="card space-y-4">
        <h3 className="font-semibold text-white">{editId ? 'Edit Package' : 'New Package'}</h3>
        <div className="grid grid-cols-2 gap-3">
          <div className="col-span-2">
            <label className="text-xs text-gray-400 mb-1 block">Package Name</label>
            <input className="input w-full" value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} placeholder="e.g. Monthly Pro" />
          </div>
          <div className="col-span-2">
            <label className="text-xs text-gray-400 mb-1 block">Description</label>
            <input className="input w-full" value={form.description} onChange={e => setForm(f => ({ ...f, description: e.target.value }))} placeholder="Optional description" />
          </div>
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Duration (days)</label>
            <input type="number" className="input w-full" value={form.days} onChange={e => setForm(f => ({ ...f, days: +e.target.value }))} min={1} />
          </div>
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Price ($)</label>
            <input type="number" className="input w-full" value={form.price} onChange={e => setForm(f => ({ ...f, price: +e.target.value }))} min={0} step="0.01" />
          </div>
        </div>
        <div className="flex gap-2">
          <button onClick={() => saveMut.mutate(form)} disabled={!form.name || saveMut.isPending} className="btn-primary text-sm">
            {saveMut.isPending ? 'Saving...' : editId ? 'Update' : 'Create Package'}
          </button>
          {editId && <button onClick={() => { setEditId(null); setForm({ name: '', description: '', days: 30, price: 0 }) }} className="btn-secondary text-sm">Cancel</button>}
        </div>
      </div>

      <div className="card space-y-3">
        <h3 className="font-semibold text-white">All Packages</h3>
        {packages.length === 0 ? (
          <p className="text-gray-500 text-sm">No packages yet</p>
        ) : packages.map(pkg => (
          <div key={pkg.id} className="flex items-center justify-between bg-dark-700 rounded-lg px-4 py-3">
            <div>
              <div className="font-medium text-white text-sm">{pkg.name}</div>
              <div className="text-xs text-gray-400">{pkg.days} days · ${pkg.price}</div>
              {pkg.description && <div className="text-xs text-gray-500 mt-0.5">{pkg.description}</div>}
            </div>
            <div className="flex gap-2">
              <button onClick={() => startEdit(pkg)} className="btn-secondary text-xs py-1 px-2">Edit</button>
              <button onClick={() => delMut.mutate(pkg.id)} className="text-rose-400 hover:text-rose-300 p-1.5 hover:bg-rose-500/10 rounded-lg transition-colors">
                <Trash2 size={14} />
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

// ── Users tab ──────────────────────────────────────────────────────────────────
function UsersTab() {
  const qc = useQueryClient()
  const { data: users = [] } = useQuery({ queryKey: ['admin-users'], queryFn: getAdminUsers })
  const toggleMut = useMutation({
    mutationFn: toggleUser,
    onSuccess: () => qc.invalidateQueries(['admin-users']),
  })

  return (
    <div className="card space-y-3">
      <h3 className="font-semibold text-white">All Users</h3>
      {users.length === 0 ? (
        <p className="text-gray-500 text-sm">No users yet</p>
      ) : users.map(u => (
        <div key={u.id} className="flex items-center justify-between bg-dark-700 rounded-lg px-4 py-3">
          <div>
            <div className="flex items-center gap-2">
              <span className="font-medium text-white text-sm">{u.name}</span>
              {u.is_admin && <span className="text-xs bg-brand-600/30 text-brand-400 px-1.5 py-0.5 rounded">Admin</span>}
            </div>
            <div className="text-xs text-gray-400">{u.email}</div>
            <div className="text-xs mt-0.5">
              {u.subscription_status === 'active' ? (
                <span className="text-emerald-400">Active sub · expires {new Date(u.subscription_end).toLocaleDateString()}</span>
              ) : (
                <span className="text-gray-500">No active subscription</span>
              )}
            </div>
          </div>
          <button
            onClick={() => toggleMut.mutate(u.id)}
            disabled={u.is_admin}
            className={`p-1.5 rounded-lg transition-colors ${u.is_admin ? 'opacity-30 cursor-not-allowed' : 'hover:bg-dark-600'}`}
            title={u.is_active ? 'Disable user' : 'Enable user'}
          >
            {u.is_active ? <ToggleRight size={20} className="text-emerald-400" /> : <ToggleLeft size={20} className="text-gray-500" />}
          </button>
        </div>
      ))}
    </div>
  )
}

// ── Subscriptions tab ─────────────────────────────────────────────────────────
function SubscriptionsTab() {
  const qc = useQueryClient()
  const { data: subs = [] } = useQuery({ queryKey: ['admin-subscriptions'], queryFn: getAdminSubscriptions })
  const { data: users = [] } = useQuery({ queryKey: ['admin-users'], queryFn: getAdminUsers })
  const { data: packages = [] } = useQuery({ queryKey: ['admin-packages'], queryFn: getAdminPackages })
  const [userId, setUserId] = useState('')
  const [pkgId, setPkgId] = useState('')

  const assignMut = useMutation({
    mutationFn: () => assignSubscription(userId, pkgId),
    onSuccess: () => { qc.invalidateQueries(['admin-subscriptions']); qc.invalidateQueries(['admin-users']); setUserId(''); setPkgId('') },
  })
  const revokeMut = useMutation({
    mutationFn: revokeSubscription,
    onSuccess: () => { qc.invalidateQueries(['admin-subscriptions']); qc.invalidateQueries(['admin-users']) },
  })

  const nonAdminUsers = users.filter(u => !u.is_admin)

  return (
    <div className="space-y-6">
      <div className="card space-y-4">
        <h3 className="font-semibold text-white">Assign Subscription</h3>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="text-xs text-gray-400 mb-1 block">User</label>
            <select className="input w-full" value={userId} onChange={e => setUserId(e.target.value)}>
              <option value="">Select user...</option>
              {nonAdminUsers.map(u => <option key={u.id} value={u.id}>{u.name} ({u.email})</option>)}
            </select>
          </div>
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Package</label>
            <select className="input w-full" value={pkgId} onChange={e => setPkgId(e.target.value)}>
              <option value="">Select package...</option>
              {packages.filter(p => p.is_active).map(p => <option key={p.id} value={p.id}>{p.name} ({p.days}d)</option>)}
            </select>
          </div>
        </div>
        <button
          onClick={() => assignMut.mutate()}
          disabled={!userId || !pkgId || assignMut.isPending}
          className="btn-primary text-sm"
        >
          {assignMut.isPending ? 'Assigning...' : 'Assign Subscription'}
        </button>
      </div>

      <div className="card space-y-3">
        <h3 className="font-semibold text-white">Active Subscriptions</h3>
        {subs.filter(s => s.status === 'active').length === 0 ? (
          <p className="text-gray-500 text-sm">No active subscriptions</p>
        ) : subs.filter(s => s.status === 'active').map(sub => {
          const u = users.find(u => u.id === sub.user_id)
          return (
            <div key={sub.id} className="flex items-center justify-between bg-dark-700 rounded-lg px-4 py-3">
              <div>
                <div className="font-medium text-white text-sm">{u?.name || sub.user_id}</div>
                <div className="text-xs text-gray-400">{sub.package_name}</div>
                <div className="text-xs text-gray-500">
                  {new Date(sub.start_date).toLocaleDateString()} → {new Date(sub.end_date).toLocaleDateString()}
                </div>
              </div>
              <div className="flex items-center gap-3">
                <span className="text-xs text-emerald-400 flex items-center gap-1">
                  <CheckCircle size={12} /> Active
                </span>
                <button
                  onClick={() => revokeMut.mutate(sub.id)}
                  className="text-rose-400 hover:text-rose-300 p-1.5 hover:bg-rose-500/10 rounded-lg transition-colors"
                  title="Revoke subscription"
                >
                  <XCircle size={14} />
                </button>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

// ── Main Admin page ────────────────────────────────────────────────────────────
export default function Admin() {
  const [tab, setTab] = useState('packages')

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="text-xl font-bold text-white">Admin Panel</h1>
        <p className="text-gray-400 text-sm">Manage packages, users, and subscriptions</p>
      </div>

      <div className="flex gap-2">
        {TABS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setTab(id)}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              tab === id ? 'bg-brand-600 text-white' : 'bg-dark-700 text-gray-400 hover:text-gray-200'
            }`}
          >
            <Icon size={15} />
            {label}
          </button>
        ))}
      </div>

      {tab === 'packages' && <PackagesTab />}
      {tab === 'users' && <UsersTab />}
      {tab === 'subscriptions' && <SubscriptionsTab />}
    </div>
  )
}
