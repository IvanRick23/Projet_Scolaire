import { useState, useEffect, type ReactNode } from 'react'
import {
  LogOut,
  LayoutDashboard,
  Users,
  AlertTriangle,
  Settings,
  Wifi,
  WifiOff,
  Bell,
  Menu,
  X,
  ScanLine,
  UserCheck,
  User as UserIcon,
} from 'lucide-react'
import type { User } from '@/types'
import { notificationsApi } from '@/api/client'

interface AppLayoutProps {
  user: User
  onLogout: () => void
  online?: boolean
  currentTab?: string
  onTabChange?: (tab: any) => void
  unreadCount?: number
  onOpenNotifications?: () => void
  children: ReactNode
}

export function AppLayout({
  user,
  onLogout,
  online = true,
  currentTab,
  onTabChange,
  unreadCount: externalUnreadCount,
  onOpenNotifications,
  children,
}: AppLayoutProps) {
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [unreadCount, setUnreadCount] = useState(externalUnreadCount ?? 0)
  const [showLogoutModal, setShowLogoutModal] = useState(false)

  const isResponsable = user.role === 'responsable'
  const isAgent = user.role === 'agent'
  const isParent = user.role === 'parent'

  // Rafraîchir le compteur de notifications non lues
  useEffect(() => {
    if (externalUnreadCount !== undefined) {
      setUnreadCount(externalUnreadCount)
      return
    }

    function refreshCount() {
      notificationsApi
        .getUnreadCount()
        .then((res) => setUnreadCount(res.non_lues))
        .catch(() => {})
    }

    refreshCount()
    const interval = setInterval(refreshCount, 20000)
    return () => clearInterval(interval)
  }, [externalUnreadCount])

  // Navigation Items selon rôle
  const navItems = isResponsable
    ? [
        { id: 'today', label: "Aujourd'hui", icon: LayoutDashboard },
        { id: 'eleves', label: 'Élèves & Badges', icon: Users },
        { id: 'anomalies', label: 'Anomalies', icon: AlertTriangle },
        { id: 'parametres', label: 'Paramètres', icon: Settings },
      ]
    : isAgent
    ? [
        { id: 'scan', label: 'Borne de Scan', icon: ScanLine },
      ]
    : [
        { id: 'enfants', label: 'Mes Enfants', icon: UserCheck },
      ]

  function handleSelectTab(tabId: string) {
    if (onTabChange) onTabChange(tabId)
    setDrawerOpen(false)
  }

  function handleTriggerLogout() {
    setShowLogoutModal(true)
  }

  function handleConfirmLogout() {
    setShowLogoutModal(false)
    onLogout()
  }

  return (
    <div className="min-h-screen bg-[var(--bg)] flex flex-col">
      {/* MODAL DE CONFIRMATION DE DÉCONNEXION */}
      {showLogoutModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-xs">
          <div className="w-full max-w-sm rounded-[14px] bg-white p-6 shadow-xl border border-[var(--border)]">
            <h3 className="text-[17px] font-semibold text-[var(--text)]">Confirmation de déconnexion</h3>
            <p className="mt-2 text-[14px] text-[var(--text-2)] leading-relaxed">
              Êtes-vous certain de vouloir vous déconnecter de votre session <strong className="text-[var(--text)]">{user.identifiant}</strong> ?
            </p>
            <div className="mt-6 flex justify-end gap-2.5">
              <button
                onClick={() => setShowLogoutModal(false)}
                className="rounded-[var(--radius)] border border-[var(--border)] bg-white px-4 py-2 text-[13px] font-medium text-[var(--text-2)] hover:bg-[var(--bg)] transition-colors"
              >
                Annuler
              </button>
              <button
                onClick={handleConfirmLogout}
                className="rounded-[var(--radius)] bg-[var(--danger)] px-4 py-2 text-[13px] font-medium text-white hover:opacity-90 transition-opacity"
              >
                Oui, me déconnecter
              </button>
            </div>
          </div>
        </div>
      )}

      {/* SIDEBAR DESKTOP POUR LE RESPONSABLE */}
      {isResponsable && (
        <aside className="fixed bottom-0 left-0 top-0 z-30 hidden w-64 flex-col border-r border-[var(--border)] bg-white lg:flex">
          <div className="flex h-[64px] items-center gap-3 px-6 border-b border-[var(--border)]">
            <span className="h-7 w-7 rounded-[8px] bg-[var(--accent)] flex items-center justify-center text-white font-bold text-sm shadow-xs">
              P
            </span>
            <div className="flex flex-col">
              <span className="text-[16px] font-semibold tracking-tight text-[var(--text)]">SchoolLogs</span>
              <span className="text-[11px] text-[var(--text-2)]">Gestion d'établissement</span>
            </div>
          </div>

          <div className="p-4 flex-1">
            <p className="px-3 mb-2 text-[11px] font-medium uppercase tracking-wider text-[var(--text-2)]">
              Menu principal
            </p>
            <nav className="space-y-1">
              {navItems.map((item) => {
                const Icon = item.icon
                const active = currentTab === item.id
                return (
                  <button
                    key={item.id}
                    onClick={() => handleSelectTab(item.id)}
                    className={`flex min-h-11 w-full items-center gap-3 rounded-[var(--radius)] px-3 text-left text-[14px] transition-colors ${
                      active
                        ? 'bg-[var(--accent-tint)] font-semibold text-[var(--accent)]'
                        : 'text-[var(--text-2)] hover:bg-[var(--bg)] hover:text-[var(--text)]'
                    }`}
                  >
                    <Icon size={18} />
                    <span>{item.label}</span>
                  </button>
                )
              })}

              {/* Bouton Notifications dans sidebar responsable */}
              <button
                onClick={() => {
                  if (onOpenNotifications) onOpenNotifications()
                  else handleSelectTab('notifications')
                }}
                className={`flex min-h-11 w-full items-center justify-between rounded-[var(--radius)] px-3 text-left text-[14px] transition-colors ${
                  currentTab === 'notifications'
                    ? 'bg-[var(--accent-tint)] font-semibold text-[var(--accent)]'
                    : 'text-[var(--text-2)] hover:bg-[var(--bg)] hover:text-[var(--text)]'
                }`}
              >
                <div className="flex items-center gap-3">
                  <Bell size={18} />
                  <span>Notifications</span>
                </div>
                {unreadCount > 0 && (
                  <span className="flex h-5 min-w-5 items-center justify-center rounded-full bg-[var(--accent)] px-1.5 text-[11px] font-bold text-white">
                    {unreadCount}
                  </span>
                )}
              </button>
            </nav>
          </div>

          <div className="mt-auto border-t border-[var(--border)] p-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3 overflow-hidden">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[var(--accent-tint)] font-semibold text-[var(--accent)] text-xs">
                  {user.identifiant.slice(0, 2).toUpperCase()}
                </span>
                <div className="truncate">
                  <p className="font-medium text-[14px] text-[var(--text)] truncate">{user.identifiant}</p>
                  <p className="text-[12px] text-[var(--text-2)] capitalize">{user.role}</p>
                </div>
              </div>
              <button
                onClick={handleTriggerLogout}
                className="flex h-9 w-9 items-center justify-center rounded-[var(--radius)] text-[var(--text-2)] hover:bg-[var(--bg)] hover:text-[var(--danger)] transition-colors"
                title="Déconnexion"
              >
                <LogOut size={16} />
              </button>
            </div>
          </div>
        </aside>
      )}

      {/* DRAWER MOBILE COULISSANT (POUR TOUTES LES VUES) */}
      {drawerOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          {/* Overlay semi-transparent */}
          <div
            className="fixed inset-0 bg-black/40 backdrop-blur-xs transition-opacity"
            onClick={() => setDrawerOpen(false)}
          />

          {/* Tiroir / Slide-bar */}
          <div className="relative flex w-[280px] max-w-[80vw] flex-col bg-white shadow-xl">
            <div className="flex h-[64px] items-center justify-between px-5 border-b border-[var(--border)]">
              <div className="flex items-center gap-2.5">
                <span className="h-7 w-7 rounded-[8px] bg-[var(--accent)] flex items-center justify-center text-white font-bold text-sm">
                  P
                </span>
                <span className="text-[16px] font-semibold text-[var(--text)]">SchoolLogs</span>
              </div>
              <button
                onClick={() => setDrawerOpen(false)}
                className="flex h-8 w-8 items-center justify-center rounded-[var(--radius)] text-[var(--text-2)] hover:bg-[var(--bg)]"
              >
                <X size={18} />
              </button>
            </div>

            <div className="p-4 flex-1 space-y-1">
              <p className="px-3 mb-2 text-[11px] font-medium uppercase tracking-wider text-[var(--text-2)]">
                Navigation
              </p>
              {navItems.map((item) => {
                const Icon = item.icon
                const active = currentTab === item.id
                return (
                  <button
                    key={item.id}
                    onClick={() => handleSelectTab(item.id)}
                    className={`flex min-h-11 w-full items-center gap-3 rounded-[var(--radius)] px-3 text-left text-[14px] transition-colors ${
                      active
                        ? 'bg-[var(--accent-tint)] font-semibold text-[var(--accent)]'
                        : 'text-[var(--text-2)] hover:bg-[var(--bg)] hover:text-[var(--text)]'
                    }`}
                  >
                    <Icon size={18} />
                    <span>{item.label}</span>
                  </button>
                )
              })}

              {/* Lien Notifications dans le tiroir mobile */}
              <button
                onClick={() => {
                  if (onOpenNotifications) onOpenNotifications()
                  else handleSelectTab('notifications')
                  setDrawerOpen(false)
                }}
                className={`flex min-h-11 w-full items-center justify-between rounded-[var(--radius)] px-3 text-left text-[14px] transition-colors ${
                  currentTab === 'notifications'
                    ? 'bg-[var(--accent-tint)] font-semibold text-[var(--accent)]'
                    : 'text-[var(--text-2)] hover:bg-[var(--bg)] hover:text-[var(--text)]'
                }`}
              >
                <div className="flex items-center gap-3">
                  <Bell size={18} />
                  <span>Notifications</span>
                </div>
                {unreadCount > 0 && (
                  <span className="flex h-5 min-w-5 items-center justify-center rounded-full bg-[var(--accent)] px-1.5 text-[11px] font-bold text-white">
                    {unreadCount}
                  </span>
                )}
              </button>
            </div>

            <div className="border-t border-[var(--border)] p-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3 overflow-hidden">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[var(--accent-tint)] font-semibold text-[var(--accent)] text-xs">
                    {user.identifiant.slice(0, 2).toUpperCase()}
                  </span>
                  <div className="truncate">
                    <p className="font-medium text-[14px] text-[var(--text)] truncate">{user.identifiant}</p>
                    <p className="text-[12px] text-[var(--text-2)] capitalize">{user.role}</p>
                  </div>
                </div>
                <button
                  onClick={handleTriggerLogout}
                  className="flex h-9 w-9 items-center justify-center rounded-[var(--radius)] text-[var(--danger)] hover:bg-[var(--danger-bg)] transition-colors"
                  title="Déconnexion"
                >
                  <LogOut size={16} />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* HEADER PRINCIPAL UNIVERSEL */}
      <div className={`flex-1 flex flex-col min-h-screen ${isResponsable ? 'lg:pl-64' : ''}`}>
        <header className="sticky top-0 z-20 flex h-[64px] items-center justify-between border-b border-[var(--border)] bg-white px-4 sm:px-8">
          <div className="flex items-center gap-3 overflow-hidden">
            {/* Bouton burger pour tiroir mobile */}
            <button
              onClick={() => setDrawerOpen(true)}
              className="flex h-9 w-9 items-center justify-center rounded-[var(--radius)] border border-[var(--border)] text-[var(--text)] hover:bg-[var(--bg)] lg:hidden shrink-0"
              title="Menu de navigation"
            >
              <Menu size={18} />
            </button>

            {!isResponsable && (
              <span className="h-7 w-7 shrink-0 rounded-[8px] bg-[var(--accent)] flex items-center justify-center text-white font-bold text-sm">
                P
              </span>
            )}
            <span className="text-[15px] font-semibold text-[var(--text)] truncate">
              {isResponsable
                ? "Panneau d'administration"
                : isAgent
                ? 'Borne de scan des passages'
                : 'Espace suivi des enfants'}
            </span>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            {/* Cloche de notification interactive */}
            <button
              onClick={() => {
                if (onOpenNotifications) onOpenNotifications()
                else if (onTabChange) onTabChange('notifications')
              }}
              className={`relative flex h-9 w-9 items-center justify-center rounded-[var(--radius)] border border-[var(--border)] transition-colors ${
                currentTab === 'notifications'
                  ? 'bg-[var(--accent-tint)] text-[var(--accent)] border-[var(--accent)]/40'
                  : 'bg-white text-[var(--text-2)] hover:text-[var(--text)] hover:bg-[var(--bg)]'
              }`}
              title="Notifications"
            >
              <Bell size={16} />
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-[var(--accent)] px-1 text-[10px] font-bold text-white shadow-xs">
                  {unreadCount > 9 ? '9+' : unreadCount}
                </span>
              )}
            </button>

            {/* Statut réseau sobre */}
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[12px] font-medium shrink-0 ${
                online ? 'bg-[var(--accent-tint)] text-[var(--accent)]' : 'bg-[var(--warn-bg)] text-[var(--warn)]'
              }`}
            >
              {online ? <Wifi size={13} /> : <WifiOff size={13} />}
              <span className="hidden xs:inline">{online ? 'Connecté' : 'Hors ligne'}</span>
            </span>

            {/* BOUTON DÉCONNEXION / PROFIL : Sur mobile -> icône Utilisateur ouvrant le tiroir/confirmation ; Sur desktop -> déconnexion avec confirmation */}
            <button
              onClick={handleTriggerLogout}
              className="flex items-center gap-1.5 rounded-[var(--radius)] border border-[var(--border)] bg-white px-2.5 py-1.5 text-[13px] font-medium text-[var(--text-2)] hover:text-[var(--danger)] hover:border-[var(--danger)]/30 transition-colors shrink-0"
              title="Profil & Déconnexion"
            >
              {/* Sur mobile, icône Utilisateur conformément à la consigne */}
              <span className="sm:hidden flex items-center gap-1">
                <UserIcon size={16} />
              </span>
              {/* Sur desktop, icône LogOut classique */}
              <span className="hidden sm:inline-flex items-center gap-1.5">
                <LogOut size={15} />
                <span>Déconnexion</span>
              </span>
            </button>
          </div>
        </header>

        {/* Zone de contenu responsive (la barre d'onglets mobile a été retirée pour laisser place exclusive au tiroir burger propre) */}
        <main className="flex-1 p-4 sm:p-8 max-w-[1280px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  )
}
