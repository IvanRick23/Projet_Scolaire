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
  const [responsableTab, setResponsableTab] = useState<'today' | 'eleves' | 'anomalies' | 'parametres'>('today')
  const [online, setOnline] = useState(navigator.onLine)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const handleOnline = () => setOnline(true)
    const handleOffline = () => setOnline(false)
    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)

    authApi
      .getMoi()
      .then((user) => setCurrentUser(user))
      .catch(() => setCurrentUser(null))
      .finally(() => setLoading(false))

    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [])

  function handleLogout() {
    authApi.logout().finally(() => {
      setCurrentUser(null)
    })
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--bg)] flex items-center justify-center text-[14px] text-[var(--text-2)]">
        Chargement de SchoolLogs…
      </div>
    )
  }

  if (!currentUser) {
    return (
      <div className="min-h-screen bg-[var(--bg)]">
        <LoginView onLoginSuccess={(user) => setCurrentUser(user)} />
      </div>
    )
  }

  return (
    <AppLayout
      user={currentUser}
      onLogout={handleLogout}
      online={online}
      currentTab={responsableTab}
      onTabChange={(tab) => setResponsableTab(tab)}
    >
      {currentUser.role === 'responsable' && (
        <ResponsableDashboardView activeTab={responsableTab} />
      )}
      {currentUser.role === 'agent' && <AgentScanView />}
      {currentUser.role === 'parent' && <ParentDashboardView />}
    </AppLayout>
  )
}
