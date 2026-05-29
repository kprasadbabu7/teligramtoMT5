import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from './contexts/AuthContext'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Signals from './pages/Signals'
import Trades from './pages/Trades'
import Settings from './pages/Settings'
import Connections from './pages/Connections'
import History from './pages/History'

const qc = new QueryClient({ defaultOptions: { queries: { staleTime: 5000, retry: 1 } } })

export default function App() {
  return (
    <QueryClientProvider client={qc}>
      <BrowserRouter>
        <AuthProvider>
          <Routes>
            <Route element={<Layout />}>
              <Route index element={<Dashboard />} />
              <Route path="signals" element={<Signals />} />
              <Route path="trades" element={<Trades />} />
              <Route path="settings" element={<Settings />} />
              <Route path="connections" element={<Connections />} />
              <Route path="history" element={<History />} />
            </Route>
          </Routes>
        </AuthProvider>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
