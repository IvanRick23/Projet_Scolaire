import { useState, useEffect } from 'react'
import {
  Bell,
  AlertTriangle,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  ArrowRight,
} from 'lucide-react'
import { Button, PageTitle, Pill } from '@/components/ui/common'
import { notificationsApi } from '@/api/client'
import type { AppNotification } from '@/types'

interface NotificationsViewProps {
  onNotificationRead?: () => void
  onNavigateToSection?: (targetTab: string) => void
}

export function NotificationsView({
  onNotificationRead,
  onNavigateToSection,
}: NotificationsViewProps) {
  const [notifications, setNotifications] = useState<AppNotification[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [limit] = useState(10)
  const [loading, setLoading] = useState(true)
  const [toast, setToast] = useState<string | null>(null)

  useEffect(() => {
    loadNotifications(page)
  }, [page])

  function showToast(msg: string) {
    setToast(msg)
    setTimeout(() => setToast(null), 3000)
  }

  async function loadNotifications(targetPage: number) {
    setLoading(true)
    try {
      const res = await notificationsApi.getNotifications(targetPage, limit)
      setNotifications(res.items)
      setTotal(res.total)

      // Marquer automatiquement en lu les notifications vues
      const nonLues = res.items.filter((item) => !item.lu)
      if (nonLues.length > 0) {
        for (const item of nonLues) {
          notificationsApi.marquerLu(item.id).catch(() => {})
        }
        if (onNotificationRead) {
          setTimeout(onNotificationRead, 500)
        }
      }
    } catch (err: any) {
      showToast(`Erreur : ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  function handleNotificationClick(n: AppNotification) {
    // Redirection vers la section concernée
    if (onNavigateToSection) {
      if (n.type === 'anomalie') {
        onNavigateToSection('anomalies')
      } else {
        onNavigateToSection('today')
      }
    }
  }

  const totalPages = Math.max(1, Math.ceil(total / limit))

  return (
    <div className="space-y-6 max-w-[800px] mx-auto">
      {toast && (
        <div className="fixed bottom-6 right-6 z-50 rounded-[var(--radius)] bg-[var(--text)] text-white px-4 py-3 shadow-lg text-[14px]">
          {toast}
        </div>
      )}

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-[20px] sm:text-[22px] font-semibold text-[var(--text)]">
            Centre de notifications
          </h1>
          <p className="text-[13px] sm:text-[14px] text-[var(--text-2)] mt-0.5">
            Messages de passage, alertes anomalies et émargements
          </p>
        </div>
        <button
          onClick={() => loadNotifications(page)}
          className="flex items-center gap-1.5 self-start sm:self-auto rounded-[var(--radius)] border border-[var(--border)] bg-white px-3 py-1.5 text-[13px] font-medium text-[var(--text-2)] hover:text-[var(--text)]"
        >
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
          <span>Actualiser</span>
        </button>
      </div>

      <div className="card overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-[14px] text-[var(--text-2)]">
            Chargement des messages…
          </div>
        ) : notifications.length === 0 ? (
          <div className="p-12 text-center text-[14px] text-[var(--text-2)]">
            <Bell size={32} className="mx-auto mb-2 text-[var(--text-2)]/50" />
            <p className="font-medium text-[var(--text)]">Aucune notification pour le moment.</p>
            <p className="text-[13px] text-[var(--text-2)] mt-1">
              Les messages liés aux passages et anomalies s'afficheront ici en temps réel.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-[var(--border)]">
            {notifications.map((n) => {
              const dt = new Date(n.date)
              return (
                <div
                  key={n.id}
                  onClick={() => handleNotificationClick(n)}
                  className="p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-colors cursor-pointer hover:bg-[var(--bg)] bg-white"
                >
                  <div className="flex items-start gap-3">
                    <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[var(--accent-tint)] text-[var(--accent)] font-semibold">
                      {n.type === 'anomalie' ? (
                        <AlertTriangle size={15} />
                      ) : (
                        <Bell size={15} />
                      )}
                    </span>
                    <div>
                      <div className="flex items-center gap-2">
                        <p className="font-semibold text-[14px] text-[var(--text)]">
                          {n.titre}
                        </p>
                      </div>
                      <p className="text-[13px] sm:text-[14px] text-[var(--text)] mt-1">
                        {n.texte}
                      </p>
                      <p className="text-[11px] sm:text-[12px] text-[var(--text-2)] mt-1.5">
                        {dt.toLocaleDateString()} à{' '}
                        {dt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 self-end sm:self-center shrink-0">
                    <span className="inline-flex items-center gap-1 text-[12px] text-[var(--accent)] font-medium">
                      Voir détails <ArrowRight size={13} />
                    </span>
                  </div>
                </div>
              )
            })}
          </div>
        )}

        {/* Barre de pagination serveur */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between border-t border-[var(--border)] px-4 py-3 bg-[var(--surface)] text-[13px]">
            <span className="text-[var(--text-2)]">
              Page {page} sur {totalPages} ({total} éléments)
            </span>
            <div className="flex items-center gap-1.5">
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="flex h-8 w-8 items-center justify-center rounded-[var(--radius)] border border-[var(--border)] bg-white text-[var(--text-2)] hover:text-[var(--text)] disabled:opacity-40 disabled:pointer-events-none"
              >
                <ChevronLeft size={16} />
              </button>
              <button
                disabled={page >= totalPages}
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                className="flex h-8 w-8 items-center justify-center rounded-[var(--radius)] border border-[var(--border)] bg-white text-[var(--text-2)] hover:text-[var(--text)] disabled:opacity-40 disabled:pointer-events-none"
              >
                <ChevronRight size={16} />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
