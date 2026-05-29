import { createContext, useContext } from 'react'

const AuthContext = createContext({ loading: false })

export function AuthProvider({ children }) {
  return <AuthContext.Provider value={{ loading: false }}>{children}</AuthContext.Provider>
}

export function useAuth() {
  return useContext(AuthContext)
}
