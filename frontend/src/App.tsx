import { useState, useEffect } from 'react'
import { authApi } from '@/api/client'
import { LoginView } from '@/views/auth/LoginView'
import { ResponsableDashboardView } from '@/views/responsable/ResponsableDashboardView'
import { AgentScanView } from '@/views/agent/AgentScanView'
import { ParentDashboardView } from '@/views/parent/ParentDashboardView'
import { AppLayout } from '@/components/layout/AppLayout'
import type { User } from '@/types'

export default function App() {
  const [currentUser, setCurrentUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  // Vérifier si une session active existe au chargement
  useEffect(() => {
    authApi
      .getMoi()
      .then((user) => setCurrentUser(user))
      .catch(() => setCurrentUser(null))
      .finally(() => setLoading(false))
  }, [])

  function handleLogout() {
    authApi.logout().finally(() => {
      setCurrentUser(null)
    })
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--bg)] flex items-center justify-center text-sm text-[var(--text-2)]">
        Chargement de l'application…
      </div>
    )
  }

  if (!currentUser) {
    return (
      <div className="min-h-screen bg-[var(--bg)] p-4">
        <LoginView onLoginSuccess={(user) => setCurrentUser(user)} />
      </div>
    )
  }

  return (
    <AppLayout user={currentUser} onLogout={handleLogout}>
      {currentUser.role === 'responsable' && <ResponsableDashboardView />}
      {currentUser.role === 'agent' && <AgentScanView />}
      {currentUser.role === 'parent' && <ParentDashboardView />}
    </AppLayout>
  )
}
