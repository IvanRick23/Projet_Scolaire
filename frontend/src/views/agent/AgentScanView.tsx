import { useState, useEffect } from 'react'
import {
  ScanLine,
  RefreshCw,
  Wifi,
  WifiOff,
  CheckCircle2,
  Clock,
  ArrowRight,
  ShieldCheck,
  Smartphone
} from 'lucide-react'
import { Button, PageTitle, Pill } from '@/components/ui/common'
import { agentApi } from '@/api/client'
import type { PointControle, PendingScanEvent } from '@/types'

const LOCAL_STORAGE_KEY = 'schoollogs_agent_pending_scans'

export function AgentScanView() {
  const [points, setPoints] = useState<PointControle[]>([])
  const [selectedPointId, setSelectedPointId] = useState<number | null>(null)
  const [pendingQueue, setPendingQueue] = useState<PendingScanEvent[]>([])
  const [codeScanInput, setCodeScanInput] = useState('')
  const [syncing, setSyncing] = useState(false)
  const [online, setOnline] = useState(navigator.onLine)
  const [toastMessage, setToastMessage] = useState<string | null>(null)

  useEffect(() => {
    const handleOnline = () => setOnline(true)
    const handleOffline = () => setOnline(false)
    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)

    const saved = localStorage.getItem(LOCAL_STORAGE_KEY)
    if (saved) {
      try {
        setPendingQueue(JSON.parse(saved))
      } catch (e) {
        // Ignorer
      }
    }

    agentApi
      .getPoints()
      .then((data) => {
        setPoints(data)
        if (data.length > 0) setSelectedPointId(data[0].id)
      })
      .catch(() => {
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

  useEffect(() => {
    localStorage.setItem(LOCAL_STORAGE_KEY, JSON.stringify(pendingQueue))
  }, [pendingQueue])

  function showToast(msg: string) {
    setToastMessage(msg)
    setTimeout(() => setToastMessage(null), 3000)
  }

  function handleRegisterScan(e?: React.FormEvent) {
    if (e) e.preventDefault()
    const code = codeScanInput.trim()
    if (!code || !selectedPointId) return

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
    setCodeScanInput('')
    showToast(`Passage enregistré (${point?.libelle}).`)
  }

  async function handleSync() {
    if (pendingQueue.length === 0) return
    if (!online) {
      showToast('Réseau indisponible. Scans conservés localement.')
      return
    }

    setSyncing(true)

    const payload = {
      appareil_id: 'terminal_portail_mobile',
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

      showToast('Synchronisation réussie avec le serveur.')
    } catch (err: any) {
      showToast(`Échec synchronisation : ${err.message}`)
    } finally {
      setSyncing(false)
    }
  }

  const enAttenteCount = pendingQueue.filter((e) => e.statut === 'en_attente').length

  return (
    <div className="mx-auto max-w-[540px] space-y-6">
      {toastMessage && (
        <div className="fixed bottom-6 right-6 z-50 rounded-[var(--radius)] bg-[var(--text)] text-white px-4 py-3 shadow-lg text-[14px]">
          {toastMessage}
        </div>
      )}

      <div>
        <PageTitle
          title="Terminal de Scan"
          note="Enregistrement des passages avec tolérance aux coupures réseau"
        />
      </div>

      {/* Sélection point de contrôle */}
      <section className="card p-4">
        <label className="block text-[13px] font-medium text-[var(--text-2)] mb-2">
          Point de contrôle actif
        </label>
        <select
          value={selectedPointId || ''}
          onChange={(e) => setSelectedPointId(Number(e.target.value))}
          className="w-full h-11 rounded-[var(--radius)] border border-[var(--border)] bg-white px-3 text-[14px] font-medium text-[var(--text)] focus:border-[var(--accent)] focus:outline-none"
        >
          {points.map((p) => (
            <option key={p.id} value={p.id}>
              {p.libelle} ({p.type.replace(/_/g, ' ')})
            </option>
          ))}
        </select>
      </section>

      {/* Cadre de lecture caméra / douchette */}
      <section className="card p-8 text-center bg-[#1A201C] text-white rounded-[14px] shadow-sm">
        <div className="relative mx-auto flex h-48 w-48 flex-col items-center justify-center rounded-[12px] border border-white/20 bg-black/20">
          <ScanLine size={44} className="text-[var(--accent-tint)] opacity-90 animate-pulse" />
          <span className="mt-3 text-[12px] tracking-wide text-white/60">PRÊT POUR LA LECTURE</span>
        </div>

        <form onSubmit={handleRegisterScan} className="mt-6 flex gap-2">
          <input
            autoFocus
            value={codeScanInput}
            onChange={(e) => setCodeScanInput(e.target.value)}
            placeholder="Scannez ou saisissez le code du badge…"
            className="flex-1 rounded-[var(--radius)] bg-white/10 border border-white/20 px-3.5 text-[14px] text-white placeholder-white/40 focus:outline-none focus:border-[var(--accent)]"
          />
          <Button
            primary
            type="submit"
            disabled={!codeScanInput.trim()}
            className="!min-h-11 !px-4"
          >
            Valider
          </Button>
        </form>
      </section>

      {/* État file d'attente locale et synchronisation */}
      <section className="card p-5 flex items-center justify-between">
        <div>
          <p className="font-semibold text-[15px] text-[var(--text)]">
            {enAttenteCount} scan{enAttenteCount > 1 ? 's' : ''} en attente
          </p>
          <p className="text-[13px] text-[var(--text-2)]">Conservé localement sur cet appareil</p>
        </div>
        <Button
          primary
          onClick={handleSync}
          disabled={syncing || enAttenteCount === 0}
          className="!min-h-11"
        >
          <RefreshCw size={16} className={syncing ? 'animate-spin' : ''} />
          {syncing ? 'Synchronisation…' : 'Synchroniser'}
        </Button>
      </section>

      {/* Journal des scans récents */}
      <div>
        <div className="flex items-center justify-between mb-3 px-1">
          <h2 className="text-[14px] font-semibold text-[var(--text-2)] uppercase tracking-wider">
            Historique récent
          </h2>
          {pendingQueue.length > 0 && (
            <button
              onClick={() => setPendingQueue([])}
              className="text-[12px] text-[var(--text-2)] hover:text-[var(--danger)] transition-colors"
            >
              Vider l'historique
            </button>
          )}
        </div>

        {pendingQueue.length === 0 ? (
          <div className="card p-6 text-center text-[14px] text-[var(--text-2)]">
            Aucun scan enregistré sur cette session.
          </div>
        ) : (
          <div className="card divide-y divide-[var(--border)] overflow-hidden">
            {pendingQueue.slice(0, 10).map((item) => (
              <div key={item.event_id} className="p-4 flex items-center justify-between gap-3 text-[14px]">
                <div className="overflow-hidden">
                  <p className="mono font-medium text-[var(--text)] truncate max-w-[280px]">
                    {item.code}
                  </p>
                  <p className="text-[12px] text-[var(--text-2)] mt-0.5">
                    {item.point_libelle} · {new Date(item.heure_locale).toLocaleTimeString()}
                  </p>
                  {item.motif && (
                    <p className="text-[12px] text-[var(--danger)] mt-0.5">Motif : {item.motif}</p>
                  )}
                </div>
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
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
