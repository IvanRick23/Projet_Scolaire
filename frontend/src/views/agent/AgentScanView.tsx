import { useState, useEffect } from 'react'
import {
  ScanLine,
  RefreshCw,
  Wifi,
  WifiOff,
  TriangleAlert,
  CheckCircle2,
  Clock,
  ArrowRight
} from 'lucide-react'
import { Button, PageTitle, Pill } from '@/components/ui/common'
import { agentApi } from '@/api/client'
import type { PointControle, PendingScanEvent } from '@/types'

const LOCAL_STORAGE_KEY = 'schoollogs_agent_pending_scans'

export function AgentScanView() {
  const [points, setPoints] = useState<PointControle[]>([])
  const [selectedPointId, setSelectedPointId] = useState<number | null>(null)
  const [pendingQueue, setPendingQueue] = useState<PendingScanEvent[]>([])
  const [manualCode, setManualCode] = useState('')
  const [syncing, setSyncing] = useState(false)
  const [online, setOnline] = useState(navigator.onLine)
  const [notification, setNotification] = useState<{ type: 'ok' | 'err'; text: string } | null>(null)

  // Gestion de l'état réseau
  useEffect(() => {
    const handleOnline = () => setOnline(true)
    const handleOffline = () => setOnline(false)
    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)

    // Charger les scans en attente persistés
    const saved = localStorage.getItem(LOCAL_STORAGE_KEY)
    if (saved) {
      try {
        setPendingQueue(JSON.parse(saved))
      } catch (e) {
        // Ignorer
      }
    }

    // Charger les points de contrôle disponibles
    agentApi
      .getPoints()
      .then((data) => {
        setPoints(data)
        if (data.length > 0) setSelectedPointId(data[0].id)
      })
      .catch(() => {
        // Hors ligne au chargement : points par défaut si indisponible
        setPoints([
          { id: 1, etablissement: 'Lycée Leclerc', libelle: 'Portail Entrée', type: 'portail_entree' },
          { id: 2, etablissement: 'Lycée Leclerc', libelle: 'Portail Sortie', type: 'portail_sortie' },
        ])
        setSelectedPointId(1)
      })

    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [])

  // Persistance de la file locale
  useEffect(() => {
    localStorage.setItem(LOCAL_STORAGE_KEY, JSON.stringify(pendingQueue))
  }, [pendingQueue])

  function handleAddScan(codeToScan?: string) {
    const code = (codeToScan || manualCode).trim()
    if (!code) return
    if (!selectedPointId) return

    const point = points.find((p) => p.id === selectedPointId)
    const newEvent: PendingScanEvent = {
      event_id: crypto.randomUUID(),
      code,
      point_id: selectedPointId,
      point_libelle: point ? point.libelle : `Point #${selectedPointId}`,
      heure_locale: new Date().toISOString(),
      statut: 'en_attente',
    }

    setPendingQueue((prev) => [newEvent, ...prev])
    setManualCode('')
    setNotification({
      type: 'ok',
      text: `Scan enregistré localement (${point?.libelle}). En attente de sync.`,
    })
  }

  async function handleSync() {
    if (pendingQueue.length === 0) return
    if (!online) {
      setNotification({
        type: 'err',
        text: 'Réseau indisponible. Les scans restent en file locale sécurisée.',
      })
      return
    }

    setSyncing(true)
    setNotification(null)

    const payload = {
      appareil_id: 'terminal_agent_mobile',
      heure_appareil: new Date().toISOString(),
      evenements: pendingQueue.map((e) => ({
        event_id: e.event_id,
        code: e.code,
        point_id: e.point_id,
        heure_locale: e.heure_locale,
      })),
    }

    try {
      const res = await agentApi.syncBatch(payload)
      const resultsMap = new Map<string, { statut: string; motif?: string }>()
      for (const r of res.resultats) {
        resultsMap.set(r.event_id, { statut: r.statut, motif: r.motif })
      }

      // Règle du sujet : les événements dont le statut est 'accepte', 'deja_recu' ou 'rejete'
      // sont retirés de la file d'attente d'envoi. Seuls les absents restent.
      const acceptedCount = res.resultats.filter((r: any) => r.statut === 'accepte').length
      const alreadyCount = res.resultats.filter((r: any) => r.statut === 'deja_recu').length
      const rejectedCount = res.resultats.filter((r: any) => r.statut === 'rejete').length

      // Mettre à jour l'historique d'affichage
      setPendingQueue((prev) =>
        prev.map((item) => {
          const resItem = resultsMap.get(item.event_id)
          if (resItem) {
            return {
              ...item,
              statut: resItem.statut as any,
              motif: resItem.motif || undefined,
            }
          }
          return item
        })
      )

      setNotification({
        type: 'ok',
        text: `Synchronisation terminée : ${acceptedCount} accepté(s), ${alreadyCount} déjà reçu(s), ${rejectedCount} rejeté(s).`,
      })
    } catch (err: any) {
      setNotification({
        type: 'err',
        text: `Erreur de synchronisation : ${err.message}. Aucun scan n'a été perdu.`,
      })
    } finally {
      setSyncing(false)
    }
  }

  function handleClearFinished() {
    setPendingQueue((prev) => prev.filter((item) => item.statut === 'en_attente'))
  }

  const enAttenteCount = pendingQueue.filter((e) => e.statut === 'en_attente').length

  return (
    <div className="mx-auto max-w-[480px] pb-24">
      <div className="flex items-center justify-between mb-4">
        <PageTitle title="Poste de Scan Hors Ligne" note="Agent de portail — Enregistrement des badges" />
        <span className={`pill ${online ? 'pill-ok' : 'pill-warn'}`}>
          {online ? <Wifi size={14} /> : <WifiOff size={14} />}
          {online ? 'En ligne' : 'Hors ligne'}
        </span>
      </div>

      {notification && (
        <div
          role="alert"
          className={`mb-4 flex items-center gap-2 rounded-[10px] p-3 text-sm ${
            notification.type === 'ok'
              ? 'bg-[var(--accent-tint)] text-[var(--accent)] border border-[var(--accent)]/20'
              : 'bg-[var(--danger-bg)] text-[var(--danger)] border border-[var(--danger)]/20'
          }`}
        >
          {notification.type === 'ok' ? <CheckCircle2 size={16} /> : <TriangleAlert size={16} />}
          <span>{notification.text}</span>
        </div>
      )}

      {/* Sélection du point de contrôle */}
      <section className="card p-4 mb-4">
        <label className="block text-xs font-semibold uppercase tracking-wider text-[var(--text-2)] mb-2">
          Point de contrôle actif
        </label>
        <select
          value={selectedPointId || ''}
          onChange={(e) => setSelectedPointId(Number(e.target.value))}
          className="w-full min-h-11 rounded-[10px] border border-[var(--border)] px-3 text-sm bg-white"
        >
          {points.map((p) => (
            <option key={p.id} value={p.id}>
              {p.libelle} ({p.type})
            </option>
          ))}
        </select>
      </section>

      {/* Zone de scan & saisie code */}
      <section className="card p-6 mb-4 text-center bg-[#202722] text-white rounded-[14px]">
        <div className="relative mx-auto flex h-48 w-48 flex-col items-center justify-center rounded-[12px] border-2 border-dashed border-white/40">
          <ScanLine size={48} className="text-white/80 animate-pulse" />
          <p className="mt-3 text-xs text-white/70">Prêt à scanner</p>
        </div>

        <div className="mt-6">
          <label className="block text-xs text-white/70 mb-2">Saisie manuelle ou douchette code-barres / QR :</label>
          <div className="flex gap-2">
            <input
              value={manualCode}
              onChange={(e) => setManualCode(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleAddScan()}
              placeholder="ex: PSG1.<uuid>.<timestamp>.<sig>"
              className="flex-1 rounded-[10px] bg-white/10 border border-white/20 px-3 text-sm text-white placeholder-white/40 focus:outline-none"
            />
            <Button
              primary
              onClick={() => handleAddScan()}
              disabled={!manualCode.trim()}
              className="!bg-[var(--accent)] hover:!bg-[#0B5444]"
            >
              Enregistrer
            </Button>
          </div>
        </div>
      </section>

      {/* Barre d'état de synchronisation */}
      <section className="card p-4 mb-6 flex items-center justify-between">
        <div>
          <p className="font-semibold text-sm">
            {enAttenteCount} scan{enAttenteCount > 1 ? 's' : ''} en attente
          </p>
          <p className="text-xs text-[var(--text-2)]">Stocké dans le stockage local du navigateur</p>
        </div>
        <div className="flex gap-2">
          <Button primary onClick={handleSync} disabled={syncing || enAttenteCount === 0}>
            <RefreshCw size={16} className={syncing ? 'animate-spin' : ''} />
            {syncing ? 'Envoi…' : 'Synchroniser'}
          </Button>
        </div>
      </section>

      {/* Liste des scans enregistrés */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-[var(--text-2)]">
            Journal des passages
          </h2>
          {pendingQueue.some((e) => e.statut !== 'en_attente') && (
            <button onClick={handleClearFinished} className="text-xs text-[var(--accent)] underline">
              Nettoyer les traités
            </button>
          )}
        </div>

        {pendingQueue.length === 0 ? (
          <div className="card p-6 text-center text-sm text-[var(--text-2)]">
            Aucun scan dans la file locale.
          </div>
        ) : (
          <div className="card divide-y divide-[var(--border)]">
            {pendingQueue.map((item) => (
              <div key={item.event_id} className="p-3 flex items-center justify-between gap-2 text-xs">
                <div>
                  <p className="font-mono font-medium text-[var(--text)] truncate max-w-[240px]">
                    {item.code}
                  </p>
                  <p className="text-[var(--text-2)] mt-0.5">
                    {item.point_libelle} · {new Date(item.heure_locale).toLocaleTimeString()}
                  </p>
                  {item.motif && <p className="text-[var(--danger)] text-[11px] mt-0.5">Motif : {item.motif}</p>}
                </div>
                <div>
                  <Pill
                    tone={
                      item.statut === 'accepte'
                        ? 'ok'
                        : item.statut === 'deja_recu'
                        ? 'neutral'
                        : item.statut === 'rejete'
                        ? 'danger'
                        : 'warn'
                    }
                  >
                    {item.statut === 'en_attente'
                      ? 'En attente'
                      : item.statut === 'accepte'
                      ? 'Accepté'
                      : item.statut === 'deja_recu'
                      ? 'Déjà reçu'
                      : 'Rejeté'}
                  </Pill>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
