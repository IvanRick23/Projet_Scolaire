import { useState, useEffect } from 'react'
import { authApi, notificationsApi } from '@/api/client'
import { LoginView } from '@/views/auth/LoginView'
import { ResponsableDashboardView } from '@/views/responsable/ResponsableDashboardView'
import { AgentScanView } from '@/views/agent/AgentScanView'
import { ParentDashboardView } from '@/views/parent/ParentDashboardView'
import { NotificationsView } from '@/views/notifications/NotificationsView'
import { AppLayout } from '@/components/layout/AppLayout'
import type { User } from '@/types'

export default function App() {
  const [currentUser, setCurrentUser] = useState<User | null>(null)
  const [responsableTab, setResponsableTab] = useState<'today' | 'eleves' | 'anomalies' | 'parametres'>('today')
  const [showNotifications, setShowNotifications] = useState(false)
  const [unreadCount, setUnreadCount] = useState(0)
  const [online, setOnline] = useState(navigator.onLine)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const handleOnline = () => setOnline(true)
    const handleOffline = () => setOnline(false)
    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)

    authApi
      .getMoi()
      .then((user) => {
        setCurrentUser(user)
        refreshUnread()
      })
      .catch(() => setCurrentUser(null))
      .finally(() => setLoading(false))

    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [])

  function refreshUnread() {
    notificationsApi
      .getUnreadCount()
      .then((res) => setUnreadCount(res.non_lues))
      .catch(() => {})
  }

  function handleLogout() {
    authApi.logout().finally(() => {
      setCurrentUser(null)
      setShowNotifications(false)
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
        <LoginView
          onLoginSuccess={(user) => {
            setCurrentUser(user)
            setShowNotifications(false)
            refreshUnread()
          }}
        />
      </div>
    )
  }

  return (
    <AppLayout
      user={currentUser}
      onLogout={handleLogout}
      online={online}
      currentTab={showNotifications ? 'notifications' : currentUser.role === 'responsable' ? responsableTab : undefined}
      onTabChange={(tab) => {
        if (tab === 'notifications') {
          setShowNotifications(true)
        } else {
          setShowNotifications(false)
          if (currentUser.role === 'responsable') {
            setResponsableTab(tab)
          }
        }
      }}
      unreadCount={unreadCount}
      onOpenNotifications={() => setShowNotifications((prev) => !prev)}
    >
      {showNotifications ? (
        <NotificationsView
          onNotificationRead={refreshUnread}
          onNavigateToSection={(targetTab) => {
            setShowNotifications(false)
            if (currentUser.role === 'responsable') {
              setResponsableTab(targetTab as any)
            }
          }}
        />
      ) : (
        <>
          {currentUser.role === 'responsable' && (
            <ResponsableDashboardView activeTab={responsableTab} />
          )}
          {currentUser.role === 'agent' && <AgentScanView />}
          {currentUser.role === 'parent' && <ParentDashboardView />}
        </>
      )}
    </AppLayout>
  )
}
