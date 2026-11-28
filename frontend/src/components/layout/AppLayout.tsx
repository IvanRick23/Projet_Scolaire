import type { ReactNode } from 'react'
import {
  LogOut,
  LayoutDashboard,
  Users,
  AlertTriangle,
  Settings,
  Wifi,
  WifiOff
} from 'lucide-react'
import type { User } from '@/types'

interface AppLayoutProps {
  user: User
  onLogout: () => void
  online?: boolean
  currentTab?: string
  onTabChange?: (tab: any) => void
  children: ReactNode
}

export function AppLayout({
  user,
  onLogout,
  online = true,
  currentTab,
  onTabChange,
  children,
}: AppLayoutProps) {
  const isResponsable = user.role === 'responsable'

  const navItems = [
    { id: 'today', label: "Aujourd'hui", icon: LayoutDashboard },
    { id: 'eleves', label: 'Élèves & Badges', icon: Users },
    { id: 'anomalies', label: 'Anomalies', icon: AlertTriangle },
    { id: 'parametres', label: 'Paramètres', icon: Settings },
  ]

  return (
    <div className="min-h-screen bg-[var(--bg)] flex">
      {/* Sidebar Desktop pour le Responsable */}
      {isResponsable && (
        <aside className="fixed bottom-0 left-0 top-0 z-30 hidden w-64 flex-col border-r border-[var(--border)] bg-white lg:flex">
          {/* Logo */}
          <div className="flex h-[64px] items-center gap-3 px-6 border-b border-[var(--border)]">
            <span className="h-6 w-6 rounded-[6px] bg-[var(--accent)] flex items-center justify-center text-white font-bold text-xs">
              P
            </span>
            <span className="text-[17px] font-semibold tracking-[-0.3px]">SchoolLogs</span>
          </div>

          {/* Navigation */}
          <div className="p-4">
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
                    onClick={() => onTabChange && onTabChange(item.id)}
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
            </nav>
          </div>

          {/* Profil utilisateur bas de sidebar */}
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
                onClick={onLogout}
                className="flex h-9 w-9 items-center justify-center rounded-[var(--radius)] text-[var(--text-2)] hover:bg-[var(--bg)] hover:text-[var(--danger)] transition-colors"
                title="Déconnexion"
              >
                <LogOut size={16} />
              </button>
            </div>
          </div>
        </aside>
      )}

      {/* Contenu principal */}
      <div className={`flex-1 flex flex-col min-h-screen ${isResponsable ? 'lg:pl-64' : ''}`}>
        {/* En-tête supérieur universel */}
        <header className="sticky top-0 z-20 flex h-[64px] items-center justify-between border-b border-[var(--border)] bg-white px-4 sm:px-8">
          <div className="flex items-center gap-2.5 overflow-hidden">
            {!isResponsable && (
              <span className="h-6 w-6 shrink-0 rounded-[6px] bg-[var(--accent)] flex items-center justify-center text-white font-bold text-xs">
                P
              </span>
            )}
            <span className="text-[14px] font-semibold text-[var(--text)] truncate">
              {user.role === 'responsable'
                ? "Panneau de gestion"
                : user.role === 'agent'
                ? 'Borne de scan des passages'
                : 'Espace suivi des enfants'}
            </span>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            {/* Statut réseau sobre */}
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[12px] font-medium shrink-0 ${
                online ? 'bg-[var(--accent-tint)] text-[var(--accent)]' : 'bg-[var(--warn-bg)] text-[var(--warn)]'
              }`}
            >
              {online ? <Wifi size={13} /> : <WifiOff size={13} />}
              <span className="hidden xs:inline">{online ? 'Connecté' : 'Hors ligne'}</span>
            </span>

            {/* Bouton de déconnexion VISIBLE PARTOUT Y COMPRIS SUR MOBILE */}
            <button
              onClick={onLogout}
              className="flex items-center gap-1.5 rounded-[var(--radius)] border border-[var(--border)] bg-white px-2.5 py-1.5 text-[13px] font-medium text-[var(--text-2)] hover:text-[var(--danger)] hover:border-[var(--danger)]/30 transition-colors shrink-0"
              title="Se déconnecter"
            >
              <LogOut size={15} />
              <span className="hidden sm:inline">Déconnexion</span>
            </button>
          </div>
        </header>

        {/* Barre d'onglets mobile pour responsable avec défilement fluide */}
        {isResponsable && (
          <div className="sticky top-[64px] z-10 flex overflow-x-auto no-scrollbar border-b border-[var(--border)] bg-white px-2 lg:hidden">
            {navItems.map((item) => {
              const active = currentTab === item.id
              return (
                <button
                  key={item.id}
                  onClick={() => onTabChange && onTabChange(item.id)}
                  className={`flex shrink-0 items-center gap-1.5 px-4 py-3 text-[13px] font-medium border-b-2 whitespace-nowrap transition-colors ${
                    active
                      ? 'border-[var(--accent)] text-[var(--accent)]'
                      : 'border-transparent text-[var(--text-2)] hover:text-[var(--text)]'
                  }`}
                >
                  <item.icon size={15} />
                  <span>{item.label}</span>
                </button>
              )
            })}
          </div>
        )}

        {/* Zone de contenu responsive */}
        <main className="flex-1 p-4 sm:p-8 max-w-[1280px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  )
}
