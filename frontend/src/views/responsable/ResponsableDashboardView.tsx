import { useState, useEffect } from 'react'
import {
  Users,
  CheckCheck,
  Clock3,
  ArrowUpRight,
  ShieldCheck,
  Search,
  CheckCircle,
  MoreHorizontal,
  RefreshCw,
  Sparkles,
} from 'lucide-react'
import { Button, PageTitle, Pill } from '@/components/ui/common'
import { responsableApi } from '@/api/client'
import type { Eleve, Passage, Anomalie, SyntheseData } from '@/types'

export function ResponsableDashboardView() {
  const [eleves, setEleves] = useState<Eleve[]>([])
  const [passages, setPassages] = useState<Passage[]>([])
  const [anomalies, setAnomalies] = useState<Anomalie[]>([])
  const [synthese, setSynthese] = useState<SyntheseData | null>(null)
  const [selectedClasse, setSelectedClasse] = useState('6eA')
  const [activeTab, setActiveTab] = useState<'today' | 'eleves' | 'anomalies'>('today')
  const [searchEleve, setSearchEleve] = useState('')
  const [loading, setLoading] = useState(true)
  const [loadingSynthese, setLoadingSynthese] = useState(false)
  const [toast, setToast] = useState<string | null>(null)

  const todayStr = new Date().toISOString().split('T')[0]

  useEffect(() => {
    loadAllData()
  }, [])

  function showToast(msg: string) {
    setToast(msg)
    setTimeout(() => setToast(null), 3500)
  }

  async function loadAllData() {
    setLoading(true)
    try {
      const [elevesData, passagesData, anomaliesData] = await Promise.all([
        responsableApi.getEleves(),
        responsableApi.getPassages(50),
        responsableApi.getAnomalies(50),
      ])
      setEleves(elevesData)
      setPassages(passagesData)
      setAnomalies(anomaliesData)
      loadSynthese(selectedClasse)
    } catch (err: any) {
      showToast(`Erreur : ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  async function loadSynthese(classe: string) {
    setLoadingSynthese(true)
    try {
      const data = await responsableApi.getSynthese(classe, todayStr)
      setSynthese(data)
    } catch (err: any) {
      showToast(`Synthèse non disponible : ${err.message}`)
    } finally {
      setLoadingSynthese(false)
    }
  }

  async function handleBadgeAction(eleveId: number) {
    try {
      await responsableApi.createOrReissueBadge(eleveId)
      showToast('Badge émis / réémis avec succès.')
      loadAllData()
    } catch (err: any) {
      showToast(`Erreur badge : ${err.message}`)
    }
  }

  const filteredEleves = eleves.filter(
    (e) =>
      e.nom.toLowerCase().includes(searchEleve.toLowerCase()) ||
      e.classe.toLowerCase().includes(searchEleve.toLowerCase())
  )

  if (loading) {
    return <div className="p-8 text-center text-sm text-[var(--text-2)]">Chargement du tableau de bord responsable…</div>
  }

  return (
    <div className="max-w-[1200px] mx-auto pb-24">
      {toast && (
        <div className="fixed bottom-6 right-6 z-50 rounded-[10px] bg-[var(--accent)] text-white px-4 py-3 shadow-lg text-sm">
          {toast}
        </div>
      )}

      {/* Navigation interne */}
      <div className="flex gap-2 mb-6 border-b border-[var(--border)] pb-3">
        <button
          onClick={() => setActiveTab('today')}
          className={`px-4 py-2 text-sm font-medium rounded-[8px] transition-colors ${
            activeTab === 'today' ? 'bg-[var(--accent-tint)] text-[var(--accent)]' : 'text-[var(--text-2)] hover:bg-white'
          }`}
        >
          Aujourd'hui & Synthèse IA
        </button>
        <button
          onClick={() => setActiveTab('eleves')}
          className={`px-4 py-2 text-sm font-medium rounded-[8px] transition-colors ${
            activeTab === 'eleves' ? 'bg-[var(--accent-tint)] text-[var(--accent)]' : 'text-[var(--text-2)] hover:bg-white'
          }`}
        >
          Élèves & Badges ({eleves.length})
        </button>
        <button
          onClick={() => setActiveTab('anomalies')}
          className={`px-4 py-2 text-sm font-medium rounded-[8px] transition-colors ${
            activeTab === 'anomalies'
              ? 'bg-[var(--accent-tint)] text-[var(--accent)]'
              : 'text-[var(--text-2)] hover:bg-white'
          }`}
        >
          Anomalies ({anomalies.length})
        </button>
      </div>

      {/* VUE 1 : Aujourd'hui & Synthèse IA */}
      {activeTab === 'today' && (
        <>
          <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
            <PageTitle title="Suivi de la journée" note="Vue d'ensemble de l'établissement" />
            <div className="flex items-center gap-2">
              <span className="text-xs text-[var(--text-2)]">Classe :</span>
              <select
                value={selectedClasse}
                onChange={(e) => {
                  setSelectedClasse(e.target.value)
                  loadSynthese(e.target.value)
                }}
                className="rounded-[8px] border border-[var(--border)] bg-white px-3 py-1.5 text-xs font-semibold"
              >
                <option value="6eA">6eA</option>
                <option value="5eB">5eB</option>
              </select>
            </div>
          </div>

          {/* Bloc Synthèse IA avec garde-fous */}
          <section className="card mb-6 overflow-hidden border-2 border-[var(--accent)]/20">
            <div className="flex items-center justify-between border-b border-[var(--border)] px-6 py-4 bg-[var(--accent-tint)]/30">
              <div className="flex items-center gap-2 font-semibold text-sm text-[var(--accent)]">
                <Sparkles size={18} />
                Synthèse assistée par IA (Garde-fous stricts)
              </div>
              <div className="flex items-center gap-2">
                {synthese && (
                  <span className="text-xs uppercase px-2 py-0.5 rounded bg-white text-[var(--text-2)] font-mono border border-[var(--border)]">
                    Origine : {synthese.origine} ({synthese.chemin})
                  </span>
                )}
                <button
                  onClick={() => loadSynthese(selectedClasse)}
                  disabled={loadingSynthese}
                  className="text-xs text-[var(--accent)] underline ml-2"
                >
                  <RefreshCw size={14} className={loadingSynthese ? 'animate-spin inline' : 'inline'} />
                </button>
              </div>
            </div>
            <div className="p-6">
              {loadingSynthese ? (
                <p className="text-sm text-[var(--text-2)]">Calcul des chiffres et rédaction de la phrase…</p>
              ) : synthese ? (
                <div>
                  <p className="text-xl font-medium leading-relaxed">{synthese.texte}</p>
                  <div className="mt-4 flex flex-wrap gap-4 text-xs text-[var(--text-2)] border-t border-[var(--border)] pt-3">
                    <span>
                      Présents : <strong>{synthese.chiffres.presents}</strong> / {synthese.chiffres.eleves_total}
                    </span>
                    <span>
                      Retards portail : <strong>{synthese.chiffres.retards_portail}</strong>
                    </span>
                    <span>
                      Sorties hors plage : <strong>{synthese.chiffres.sorties_hors_plage.length}</strong>
                    </span>
                    <span>
                      Total anomalies : <strong>{synthese.chiffres.anomalies_total}</strong>
                    </span>
                  </div>
                </div>
              ) : (
                <p className="text-sm text-[var(--text-2)]">Aucune synthèse disponible.</p>
              )}
            </div>
          </section>

          {/* Cartes métriques */}
          {synthese && (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
              <div className="card p-4">
                <span className="text-xs text-[var(--text-2)]">Élèves présents</span>
                <p className="text-2xl font-bold mt-2">
                  {synthese.chiffres.presents}{' '}
                  <span className="text-sm font-normal text-[var(--text-2)]">/ {synthese.chiffres.eleves_total}</span>
                </p>
              </div>
              <div className="card p-4">
                <span className="text-xs text-[var(--text-2)]">Retards au portail</span>
                <p className="text-2xl font-bold mt-2 text-[var(--warn)]">{synthese.chiffres.retards_portail}</p>
              </div>
              <div className="card p-4">
                <span className="text-xs text-[var(--text-2)]">Sorties hors plage</span>
                <p className="text-2xl font-bold mt-2 text-[var(--danger)]">
                  {synthese.chiffres.sorties_hors_plage.length}
                </p>
              </div>
              <div className="card p-4">
                <span className="text-xs text-[var(--text-2)]">Anomalies ouvertes</span>
                <p className="text-2xl font-bold mt-2">{anomalies.filter((a) => a.etat === 'ouverte').length}</p>
              </div>
            </div>
          )}

          {/* Derniers passages de la journée */}
          <section className="card">
            <div className="p-4 border-b border-[var(--border)] flex items-center justify-between">
              <h3 className="font-semibold text-sm">Derniers passages enregistrés ({passages.length})</h3>
              <button onClick={loadAllData} className="text-xs text-[var(--accent)] underline">
                Actualiser
              </button>
            </div>
            <div className="divide-y divide-[var(--border)] max-h-[400px] overflow-y-auto">
              {passages.map((p) => (
                <div key={p.id} className="p-3 flex items-center justify-between text-xs">
                  <div>
                    <span className="font-semibold text-[var(--text)]">Point #{p.point_id}</span>
                    <span className="text-[var(--text-2)] ml-2">
                      {new Date(p.heure_corrigee).toLocaleTimeString()}
                    </span>
                    {p.horloge_suspecte && (
                      <span className="ml-2 text-[var(--warn)] font-medium">⚠️ Horloge appareil décalée</span>
                    )}
                  </div>
                  <Pill tone={p.statut === 'accepte' ? 'ok' : 'danger'}>{p.statut}</Pill>
                </div>
              ))}
            </div>
          </section>
        </>
      )}

      {/* VUE 2 : Élèves & Badges */}
      {activeTab === 'eleves' && (
        <section className="card">
          <div className="p-4 border-b border-[var(--border)] flex items-center justify-between">
            <input
              type="text"
              placeholder="Rechercher un élève ou une classe…"
              value={searchEleve}
              onChange={(e) => setSearchEleve(e.target.value)}
              className="rounded-[8px] border border-[var(--border)] px-3 py-1.5 text-xs w-64"
            />
          </div>
          <div className="divide-y divide-[var(--border)]">
            {filteredEleves.map((e) => (
              <div key={e.id} className="p-4 flex items-center justify-between">
                <div>
                  <p className="font-semibold text-sm">{e.nom}</p>
                  <p className="text-xs text-[var(--text-2)]">
                    {e.classe} · {e.etablissement}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Button onClick={() => handleBadgeAction(e.id)} className="!min-h-9 !text-xs">
                    Émettre / Réémettre badge
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* VUE 3 : Anomalies */}
      {activeTab === 'anomalies' && (
        <section className="card divide-y divide-[var(--border)]">
          {anomalies.length === 0 ? (
            <div className="p-6 text-center text-xs text-[var(--text-2)]">Aucune anomalie signalée.</div>
          ) : (
            anomalies.map((a) => (
              <div key={a.id} className="p-4 flex items-center justify-between text-xs">
                <div>
                  <p className="font-semibold text-sm capitalize">{a.type.replace(/_/g, ' ')}</p>
                  <p className="text-[var(--text-2)] mt-0.5">
                    Élève #{a.eleve_id} · Date : {a.date_locale}
                  </p>
                </div>
                <Pill tone={a.etat === 'resolue' ? 'ok' : 'warn'}>{a.etat}</Pill>
              </div>
            ))
          )}
        </section>
      )}
    </div>
  )
}
