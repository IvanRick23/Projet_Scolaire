import { useState, useEffect } from 'react'
import {
  Users,
  AlertTriangle,
  QrCode,
  ArrowLeft,
  Clock,
  CheckCircle2,
  Calendar,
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

  useEffect(() => {
    const cachedEnfants = localStorage.getItem('schoollogs_cache_enfants')
    if (cachedEnfants) {
      try {
        const parsed = JSON.parse(cachedEnfants)
        setEnfants(parsed)
        if (parsed.length > 0) selectChild(parsed[0])
      } catch (e) {}
    }

    parentApi
      .getEnfants()
      .then((data) => {
        setEnfants(data)
        localStorage.setItem('schoollogs_cache_enfants', JSON.stringify(data))
        if (data.length > 0) {
          selectChild(data[0])
        }
      })
      .catch((err) => {
        if (!cachedEnfants) {
          setErrorMsg(err.message || 'Impossible de charger vos enfants.')
        }
      })
      .finally(() => setLoading(false))
  }, [])

  function selectChild(enfant: Eleve) {
    setSelectedEnfant(enfant)
    setShowBadgeModal(false)
    setBadgeCode(null)
    setBadgeError(null)

    const cacheKey = `schoollogs_cache_enf_${enfant.id}`
    const cachedData = localStorage.getItem(cacheKey)
    if (cachedData) {
      try {
        const d = JSON.parse(cachedData)
        setPassages(d.passages || [])
        setAnomalies(d.anomalies || [])
      } catch (e) {}
    }

    Promise.all([parentApi.getPassages(enfant.id), parentApi.getAnomalies(enfant.id)])
      .then(([passData, anomData]) => {
        setPassages(passData)
        setAnomalies(anomData)
        localStorage.setItem(cacheKey, JSON.stringify({ passages: passData, anomalies: anomData }))
      })
      .catch((err) => {
        if (!cachedData) {
          setErrorMsg(err.message || 'Erreur lors du chargement des données.')
        }
      })
  }

  useEffect(() => {
    if (!showBadgeModal || !selectedEnfant) return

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
    const interval = setInterval(fetchCode, 10000)
    const countdown = setInterval(() => {
      setSecondsRemaining((sec) => (sec > 0 ? sec - 1 : 0))
    }, 1000)

    return () => {
      clearInterval(interval)
      clearInterval(countdown)
    }
  }, [showBadgeModal, selectedEnfant])

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center text-[14px] text-[var(--text-2)]">
        Chargement de votre espace famille…
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-[540px] space-y-6">
      <PageTitle title="Espace Famille" note="Suivi des passages et accès badge de vos enfants" />

      {errorMsg && (
        <div className="rounded-[var(--radius)] bg-[var(--danger-bg)] p-3.5 text-[14px] text-[var(--danger)]">
          {errorMsg}
        </div>
      )}

      {/* Onglets d'enfants si multiple */}
      {enfants.length > 1 && (
        <div className="flex gap-2 border-b border-[var(--border)] pb-2">
          {enfants.map((enf) => (
            <button
              key={enf.id}
              onClick={() => selectChild(enf)}
              className={`rounded-[var(--radius)] px-4 py-2 text-[14px] font-medium transition-colors ${
                selectedEnfant?.id === enf.id
                  ? 'bg-[var(--accent-tint)] text-[var(--accent)]'
                  : 'text-[var(--text-2)] hover:bg-white'
              }`}
            >
              {enf.nom}
            </button>
          ))}
        </div>
      )}

      {selectedEnfant && (
        <>
          {/* Fiche de l'enfant */}
          <section className="card p-6 flex items-center justify-between">
            <div>
              <h2 className="text-[18px] font-semibold text-[var(--text)]">{selectedEnfant.nom}</h2>
              <p className="text-[14px] text-[var(--text-2)] mt-0.5">
                Classe {selectedEnfant.classe} · {selectedEnfant.etablissement}
              </p>
            </div>
            <Button primary onClick={() => setShowBadgeModal(true)}>
              <QrCode size={18} />
              Badge de passage
            </Button>
          </section>

          {/* Affichage Badge dynamique sécurisé */}
          {showBadgeModal && (
            <section className="card p-7 text-center">
              <div className="flex items-center justify-between mb-4">
                <span className="text-[13px] font-medium text-[var(--text-2)]">Badge sécurisé anti-copie</span>
                <button
                  onClick={() => setShowBadgeModal(false)}
                  className="text-[13px] text-[var(--text-2)] hover:text-[var(--text)] underline"
                >
                  Fermer
                </button>
              </div>

              {badgeError ? (
                <div className="py-6 text-[var(--danger)]">
                  <AlertTriangle size={32} className="mx-auto mb-2" />
                  <p className="text-[14px] font-medium">{badgeError}</p>
                </div>
              ) : badgeCode ? (
                <div className="space-y-4">
                  <div className="mx-auto flex justify-center bg-white p-4 rounded-[12px] border border-[var(--border)] max-w-[240px]">
                    <QRCodeSVG value={badgeCode.code} size={200} level="M" />
                  </div>

                  {/* Code texte de secours si la caméra de l'agent est défectueuse */}
                  <div className="rounded-[var(--radius)] border border-[var(--border)] bg-[var(--surface)] p-3 text-center space-y-1">
                    <p className="text-[11px] font-medium uppercase tracking-wider text-[var(--text-2)]">
                      Code de secours (6 chiffres · renouvelé toutes les 10s)
                    </p>
                    <p className="mono font-bold text-[24px] tracking-[0.25em] text-[var(--accent)] select-all">
                      {badgeCode.code_court || badgeCode.code.slice(0, 6)}
                    </p>
                    <p className="text-[11px] text-[var(--text-2)]">
                      À dicter ou saisir si la caméra du portail est défectueuse
                    </p>
                  </div>

                  <div className="space-y-1">
                    <p className="text-[12px] text-[var(--text-2)]">QR Code dynamique (durée 25s) et code 6 chiffres synchronisés.</p>
                    <p className="mono text-[13px] font-medium text-[var(--accent)]">
                      Renouvellement automatique dans {secondsRemaining % 10 || 10}s
                    </p>
                  </div>
                </div>
              ) : (
                <div className="py-8 text-[14px] text-[var(--text-2)]">Génération du code sécurisé…</div>
              )}
            </section>
          )}

          {/* Anomalies signalées */}
          {anomalies.length > 0 && (
            <div className="space-y-3">
              <h3 className="text-[14px] font-semibold text-[var(--text-2)] uppercase tracking-wider">
                Notifications d'événements
              </h3>
              <div className="space-y-2">
                {anomalies.map((anom) => (
                  <div
                    key={anom.id}
                    className="card p-4 flex items-center justify-between border-l-4 border-l-[var(--warn)]"
                  >
                    <div>
                      <p className="font-semibold text-[14px] capitalize text-[var(--text)]">
                        {anom.type.replace(/_/g, ' ')}
                      </p>
                      <p className="text-[13px] text-[var(--text-2)] mt-0.5">
                        Date : {anom.date_locale}
                      </p>
                    </div>
                    <Pill tone={anom.etat === 'resolue' ? 'ok' : 'warn'}>
                      {anom.etat === 'resolue' ? 'Résolue' : 'En cours'}
                    </Pill>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Passages de l'enfant */}
          <div className="space-y-3">
            <h3 className="text-[14px] font-semibold text-[var(--text-2)] uppercase tracking-wider">
              Historique des passages
            </h3>

            {passages.length === 0 ? (
              <div className="card p-6 text-center text-[14px] text-[var(--text-2)]">
                Aucun passage enregistré pour cet élève.
              </div>
            ) : (
              <div className="card divide-y divide-[var(--border)] overflow-hidden">
                {passages.map((p) => {
                  const dt = new Date(p.heure_corrigee)
                  return (
                    <div key={p.id} className="p-4 flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-[var(--accent-tint)] text-[var(--accent)]">
                          <CheckCircle2 size={18} />
                        </span>
                        <div>
                          <p className="font-medium text-[15px] text-[var(--text)]">
                            {p.point_libelle || `Point de passage #${p.point_id}`}
                          </p>
                          <p className="text-[13px] text-[var(--text-2)]">
                            {dt.toLocaleDateString()} à{' '}
                            {dt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                          </p>
                        </div>
                      </div>
                      <Pill tone="ok">Validé</Pill>
                    </div>
                  )
                })}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  )
}
