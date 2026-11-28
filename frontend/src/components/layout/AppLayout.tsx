import type { ReactNode } from 'react'
import { LogOut, DoorOpen, Shield, Users, ScanLine, HeartHandshake } from 'lucide-react'
import type { User } from '@/types'

interface AppLayoutProps {
  user: User
  onLogout: () => void
  children: ReactNode
}

export function AppLayout({ user, onLogout, children }: AppLayoutProps) {
  const roleLabels: Record<string, string> = {
    responsable: 'Responsable Établissement',
    agent: 'Agent de Portail',
    parent: 'Espace Famille',
  }

  const roleIcons: Record<string, any> = {
    responsable: Shield,
    agent: ScanLine,
    parent: HeartHandshake,
  }

  const RoleIcon = roleIcons[user.role] || Users

  return (
    <div className="min-h-screen bg-[var(--bg)] flex flex-col">
      {/* Header unifié */}
      <header className="border-b border-[var(--border)] bg-white sticky top-0 z-40">
        <div className="mx-auto flex min-h-[64px] max-w-[1200px] items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <span className="h-6 w-6 rounded-[6px] bg-[var(--accent)] flex items-center justify-center text-white font-bold text-xs">
              P
            </span>
            <div className="flex items-baseline gap-2">
              <span className="font-bold text-base text-[var(--text)]">SchoolLogs</span>
              <span className="text-xs text-[var(--text-2)] hidden sm:inline">Module Passage</span>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2 border-r border-[var(--border)] pr-4 text-xs">
              <RoleIcon size={16} className="text-[var(--accent)]" />
              <div className="text-right">
                <p className="font-semibold text-[var(--text)]">{user.identifiant}</p>
                <p className="text-[11px] text-[var(--text-2)]">{roleLabels[user.role] || user.role}</p>
              </div>
            </div>

            <button
              onClick={onLogout}
              className="flex items-center gap-1.5 text-xs text-[var(--danger)] hover:underline"
              title="Se déconnecter"
            >
              <LogOut size={16} />
              <span className="hidden sm:inline">Déconnexion</span>
            </button>
          </div>
        </div>
      </header>

      {/* Corps principal */}
      <main className="flex-1 mx-auto w-full max-w-[1200px] px-4 sm:px-6 pt-6">
        {children}
      </main>
    </div>
  )
}
