import { useState, useEffect } from 'react'
import {
  Users,
  AlertTriangle,
  QrCode,
  ArrowLeft,
  Clock,
  MapPin,
  CheckCircle2,
  RefreshCw,
} from 'lucide-react'
import { QRCodeSVG } from 'qrcode.react'
import { Button, PageTitle, Pill } from '@/components/ui/common'
import { parentApi } from '@/api/client'
import type { Eleve, Passage, Anomalie, BadgeCodeResponse } from '@/types'

export function ParentDashboardView() {
  const [enfants, setEnfants] = useState<Eleve[]>([])
  const [selectedEnfant, setSelectedEnfant] = useState<Eleve | null>(null)
  const [passages, setPassages] = useState<Passage[]>([])
  const [anomalies, setAnomalies] = useState<Anomalie[]>([])
  const [badgeCode, setBadgeCode] = useState<BadgeCodeResponse | null>(null)
  const [badgeError, setBadgeError] = useState<string | null>(null)
  const [showBadgeModal, setShowBadgeModal] = useState(false)
  const [secondsRemaining, setSecondsRemaining] = useState<number>(30)
  const [loading, setLoading] = useState(true)
  const [errorMsg, setErrorMsg] = useState('')

  // Charger la liste des enfants
  useEffect(() => {
    parentApi
      .getEnfants()
      .then((data) => {
        setEnfants(data)
        if (data.length > 0) {
          selectChild(data[0])
        }
      })
      .catch((err) => {
        setErrorMsg(err.message || 'Impossible de charger vos enfants.')
      })
      .finally(() => setLoading(false))
  }, [])

  function selectChild(enfant: Eleve) {
    setSelectedEnfant(enfant)
    setShowBadgeModal(false)
    setBadgeCode(null)
    setBadgeError(null)

    // Charger passages et anomalies pour cet enfant
    Promise.all([parentApi.getPassages(enfant.id), parentApi.getAnomalies(enfant.id)])
      .then(([passData, anomData]) => {
        setPassages(passData)
        setAnomalies(anomData)
      })
      .catch((err) => {
        setErrorMsg(err.message || 'Erreur de chargement des données.')
      })
  }

  // Rafraîchissement automatique du code badge tournant
  useEffect(() => {
    if (!showBadgeModal || !selectedEnfant) return

    let timer: any

    function fetchCode() {
      if (!selectedEnfant) return
      parentApi
        .getBadgeCode(selectedEnfant.id)
        .then((codeResp) => {
          setBadgeCode(codeResp)
          setBadgeError(null)
          const nowSec = Math.floor(Date.now() / 1000)
          setSecondsRemaining(Math.max(0, codeResp.valable_jusqu_a - nowSec))
        })
        .catch((err) => {
          setBadgeError(err.message || 'Badge non disponible.')
          setBadgeCode(null)
        })
    }

    fetchCode()
    // Rafraîchir toutes les 30 secondes
    const interval = setInterval(fetchCode, 30000)

    // Compteur seconde par seconde
    const countdown = setInterval(() => {
      setSecondsRemaining((sec) => (sec > 0 ? sec - 1 : 0))
    }, 1000)

    return () => {
      clearInterval(interval)
      clearInterval(countdown)
    }
  }, [showBadgeModal, selectedEnfant])

  if (loading) {
    return <div className="p-8 text-center text-sm text-[var(--text-2)]">Chargement de votre espace parent…</div>
  }

  return (
    <div className="mx-auto max-w-[500px] pb-24">
      <PageTitle title="Espace Famille" note="Suivi en direct des passages de vos enfants" />

      {errorMsg && (
        <div className="mb-4 rounded-[10px] bg-[var(--danger-bg)] p-3 text-sm text-[var(--danger)]">
          {errorMsg}
        </div>
      )}

      {/* Sélection d'enfants si plusieurs enfants rattachés */}
      {enfants.length > 1 && (
        <div className="flex gap-2 mb-6 overflow-x-auto pb-1">
          {enfants.map((enf) => (
            <button
              key={enf.id}
              onClick={() => selectChild(enf)}
              className={`flex-1 min-h-12 rounded-[10px] border px-4 text-left transition-colors ${
                selectedEnfant?.id === enf.id
                  ? 'border-[var(--accent)] bg-[var(--accent-tint)] font-semibold text-[var(--accent)]'
                  : 'border-[var(--border)] bg-white text-[var(--text-2)]'
              }`}
            >
              <p className="text-sm">{enf.nom}</p>
              <p className="text-xs font-normal opacity-80">{enf.classe}</p>
            </button>
          ))}
        </div>
      )}

      {selectedEnfant && (
        <>
          {/* Fiche de l'enfant actif */}
          <section className="card p-5 mb-5 flex items-center justify-between">
            <div>
              <h2 className="text-lg font-bold">{selectedEnfant.nom}</h2>
              <p className="text-xs text-[var(--text-2)] mt-0.5">
                {selectedEnfant.classe} · {selectedEnfant.etablissement}
              </p>
            </div>
            <Button primary onClick={() => setShowBadgeModal(true)}>
              <QrCode size={18} />
              Badge
            </Button>
          </section>

          {/* Modal / Vue Badge dynamique */}
          {showBadgeModal && (
            <div className="card p-6 mb-6 text-center border-2 border-[var(--accent)]/30 bg-gradient-to-b from-[var(--accent-tint)]/20 to-white">
              <div className="flex items-center justify-between mb-4">
                <span className="text-xs font-semibold uppercase tracking-wider text-[var(--accent)]">
                  Code badge tournant
                </span>
                <button
                  onClick={() => setShowBadgeModal(false)}
                  className="text-xs text-[var(--text-2)] hover:text-black underline"
                >
                  Fermer
                </button>
              </div>

              {badgeError ? (
                <div className="py-8 text-[var(--danger)]">
                  <AlertTriangle size={32} className="mx-auto mb-2" />
                  <p className="text-sm font-medium">{badgeError}</p>
                  <p className="text-xs text-[var(--text-2)] mt-1">
                    Veuillez contacter l'établissement pour activer ou renouveler le badge.
                  </p>
                </div>
              ) : badgeCode ? (
                <div>
                  <div className="my-4 flex justify-center bg-white p-4 rounded-[12px] shadow-sm max-w-[240px] mx-auto border border-[var(--border)]">
                    <QRCodeSVG value={badgeCode.code} size={200} level="M" />
                  </div>
                  <div className="mt-3">
                    <p className="text-xs text-[var(--text-2)]">Ce code change automatiquement toutes les 30s.</p>
                    <p className="font-mono text-sm font-bold text-[var(--accent)] mt-1">
                      Expire dans {secondsRemaining} seconde{secondsRemaining > 1 ? 's' : ''}
                    </p>
                  </div>
                </div>
              ) : (
                <div className="py-8 text-xs text-[var(--text-2)]">Génération du code sécurisé…</div>
              )}
            </div>
          )}

          {/* Alertes & Anomalies */}
          {anomalies.length > 0 && (
            <section className="mb-6">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-2)] mb-2 flex items-center gap-1.5">
                <AlertTriangle size={14} className="text-[var(--warn)]" />
                Événements à votre attention
              </h3>
              <div className="space-y-2">
                {anomalies.map((anom) => (
                  <div
                    key={anom.id}
                    className="card p-4 border-l-4 border-l-[var(--warn)] bg-white text-xs leading-5"
                  >
                    <div className="flex items-center justify-between font-semibold text-sm mb-1">
                      <span className="capitalize">{anom.type.replace('_', ' ')}</span>
                      <Pill tone={anom.etat === 'resolue' ? 'ok' : 'warn'}>{anom.etat}</Pill>
                    </div>
                    <p className="text-[var(--text-2)]">
                      Date : {anom.date_locale} {anom.point_libelle && `· ${anom.point_libelle}`}
                    </p>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* Historique des passages acceptés */}
          <section>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-2)] mb-2">
              Passages enregistrés
            </h3>
            {passages.length === 0 ? (
              <div className="card p-6 text-center text-xs text-[var(--text-2)]">
                Aucun passage enregistré pour le moment.
              </div>
            ) : (
              <div className="card divide-y divide-[var(--border)]">
                {passages.map((p) => (
                  <div key={p.id} className="p-3.5 flex items-center justify-between text-xs">
                    <div className="flex items-center gap-3">
                      <span className="flex h-7 w-7 items-center justify-center rounded-full bg-[var(--accent-tint)] text-[var(--accent)]">
                        <CheckCircle2 size={16} />
                      </span>
                      <div>
                        <p className="font-semibold text-sm">{p.point_libelle || `Point #${p.point_id}`}</p>
                        <p className="text-[var(--text-2)]">
                          {new Date(p.heure_corrigee).toLocaleDateString()} à{' '}
                          {new Date(p.heure_corrigee).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </p>
                      </div>
                    </div>
                    <Pill tone="ok">Validé</Pill>
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  )
}
