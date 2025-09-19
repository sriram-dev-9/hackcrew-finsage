'use client'

import { AuthProvider } from '@/lib/auth/AuthProvider'

export function AuthWrapper({ children }) {
  return (
    <AuthProvider>
      {children}
    </AuthProvider>
  )
}