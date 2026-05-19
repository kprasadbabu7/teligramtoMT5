import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { LayoutDashboard, Radio, TrendingUp, Settings, Wifi, WifiOff, ShieldCheck, LogOut } from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import { getMT5Account, getTelegramStatus } from '../api'
import { useAuth } from '../contexts/AuthContext'

export default function Layout() {
  const { data: mt5 } = useQuery({ queryKey: ['mt5-account'], queryFn: getMT5Account, refetchInterval: 10000 })
  const { data: tg } = useQuery({ queryKey: ['tg-status'], queryFn: getTelegramStatus, refetchInterval: 10000 })
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const NAV = [
    { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
    { to: '/signals', icon: Radio, label: 'Signals' },
    { to: '/trades', icon: TrendingUp, label: 'Trades' },
    { to: '/settings', icon: Settings, label: 'Settings' },
    ...(user?.is_admin ? [{ to: '/admin', icon: ShieldCheck, label: 'Admin' }] : []),
  ]

  function handleLogout() {
    logout()
    navigate('/login')
  }

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Sidebar */}
      <aside className="w-64 bg-dark-800 border-r border-dark-600 flex flex-col shrink-0">
        {/* Logo */}
        <div className="p-5 border-b border-dark-600">
          <div className="flex items-center gap-3">
            <span className="text-2xl">📡</span>
            <div>
              <div className="font-bold text-white text-sm leading-tight">TG→MT5 Copier</div>
              <div className="text-xs text-gray-400">Signal Automation</div>
            </div>
          </div>
        </div>

        {/* Nav */}
        <nav className="flex-1 p-3 space-y-1">
          {NAV.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-colors ${
                  isActive
                    ? 'bg-brand-600 text-white font-medium'
                    : 'text-gray-400 hover:bg-dark-700 hover:text-gray-100'
                }`
              }
            >
              <Icon size={16} />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* Status + User */}
        <div className="p-3 border-t border-dark-600 space-y-2">
          <div className="flex items-center justify-between text-xs px-2">
            <span className="text-gray-400 flex items-center gap-1.5">
              {mt5?.connected ? <Wifi size={12} className="text-emerald-400" /> : <WifiOff size={12} className="text-rose-400" />}
              MT5
            </span>
            <span className={mt5?.connected ? 'text-emerald-400' : 'text-rose-400'}>
              {mt5?.connected ? 'Connected' : 'Offline'}
            </span>
          </div>
          <div className="flex items-center justify-between text-xs px-2">
            <span className="text-gray-400 flex items-center gap-1.5">
              {tg?.connected ? <Wifi size={12} className="text-sky-400" /> : <WifiOff size={12} className="text-gray-500" />}
              Telegram
            </span>
            <span className={tg?.connected ? 'text-sky-400' : 'text-gray-500'}>
              {tg?.connected ? `${tg.monitored_channels} channels` : 'Offline'}
            </span>
          </div>
          {mt5?.balance !== undefined && (
            <div className="bg-dark-700 rounded-lg p-2 text-xs">
              <div className="text-gray-400">Balance</div>
              <div className="font-bold text-white">${mt5.balance?.toFixed(2)}</div>
              <div className={`${mt5.profit >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                P&L: {mt5.profit >= 0 ? '+' : ''}{mt5.profit?.toFixed(2)}
              </div>
            </div>
          )}
          {/* User info + logout */}
          {user && (
            <div className="flex items-center justify-between bg-dark-700 rounded-lg px-3 py-2">
              <div className="min-w-0">
                <div className="text-xs font-medium text-white truncate">{user.name}</div>
                <div className="text-xs text-gray-500 truncate">{user.is_admin ? 'Admin' : 'User'}</div>
              </div>
              <button onClick={handleLogout} className="text-gray-400 hover:text-rose-400 transition-colors ml-2 shrink-0" title="Logout">
                <LogOut size={14} />
              </button>
            </div>
          )}
        </div>
      </aside>

      {/* Main */}
      <main className="flex-1 overflow-auto">
        <Outlet />
      </main>
    </div>
  )
}
