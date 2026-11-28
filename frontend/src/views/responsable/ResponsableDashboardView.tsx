import { useState, useEffect } from 'react'
import {
  Users,
  AlertTriangle,
  Clock3,
  ArrowUpRight,
  Sparkles,
  RefreshCw,
  Search,
  CheckCircle,
  Shield,
  Check,
  ChevronRight,
} from 'lucide-react'
import { Button, PageTitle, Pill } from '@/components/ui/common'
import { responsableApi } from '@/api/client'
import type { Eleve, Passage, Anomalie, SyntheseData } from '@/types'

export function ResponsableDashboardView({ activeTab = 'today' }: { activeTab?: 'today' | 'eleves' | 'anomalies' }) {
  const [eleves, setEleves] = useState<Eleve[]>([])
  const [passages, setPassages] = useState<Passage[]>([])
  const [anomalies, setAnomalies] = useState<Anomalie[]>([])
  const [synthese, setSynthese] = useState<SyntheseData | null>(null)
  const [selectedClasse, setSelectedClasse] = useState('6eA')
  const [searchEleve, setSearchEleve] = useState('')
  const [filterAnomalie, setFilterAnomalie] = useState<'tout' | 'ouverte' | 'resolue'>('tout')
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
      showToast(`Synthèse indisponible : ${err.message}`)
    } finally {
      setLoadingSynthese(false)
    }
  }

  async function handleBadgeAction(eleveId: number) {
    try {
      await responsableApi.createOrReissueBadge(eleveId)
      showToast('Badge émis / renouvelé avec succès.')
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

  const filteredAnomalies = anomalies.filter((a) => {
    if (filterAnomalie === 'tout') return true
    return a.etat === filterAnomalie
  })

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center text-[14px] text-[var(--text-2)]">
        Chargement des données de l'établissement…
      </div>
    )
  }

  return (
    <div>
      {toast && (
        <div className="fixed bottom-6 right-6 z-50 rounded-[var(--radius)] bg-[var(--text)] text-white px-4 py-3 shadow-lg text-[14px]">
          {toast}
        </div>
      )}

      {/* VUE 1 : Aujourd'hui & Synthèse IA */}
      {activeTab === 'today' && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <PageTitle
              title="Aujourd'hui"
              note="Synthèse en temps réel des flux et émargements scolaires"
            />
            <div className="flex items-center gap-2">
              <span className="text-[13px] text-[var(--text-2)] font-medium">Classe suivie :</span>
              <select
                value={selectedClasse}
                onChange={(e) => {
                  setSelectedClasse(e.target.value)
                  loadSynthese(e.target.value)
                }}
                className="h-9 rounded-[var(--radius)] border border-[var(--border)] bg-white px-3 text-[13px] font-medium text-[var(--text)]"
              >
                <option value="6eA">Classe 6eA</option>
                <option value="5eB">Classe 5eB</option>
              </select>
            </div>
          </div>

          {/* Synthèse assistée par IA avec garde-fous stricts */}
          <section className="card overflow-hidden">
            <div className="flex items-center justify-between border-b border-[var(--border)] px-6 py-4 bg-[var(--surface)]">
              <div className="flex items-center gap-2 font-medium text-[15px] text-[var(--text)]">
                <span className="flex h-7 w-7 items-center justify-center rounded-md bg-[var(--accent-tint)] text-[var(--accent)]">
                  <Sparkles size={16} />
                </span>
                <span>Synthèse du jour</span>
              </div>
              <div className="flex items-center gap-3">
                {synthese && (
                  <span className="text-[12px] text-[var(--text-2)]">
                    Rédigé via {synthese.origine === 'modele' ? 'modèle IA' : 'gabarit sécurisé'}
                  </span>
                )}
                <button
                  onClick={() => loadSynthese(selectedClasse)}
                  disabled={loadingSynthese}
                  className="flex h-8 w-8 items-center justify-center rounded-[var(--radius)] text-[var(--text-2)] hover:bg-[var(--bg)]"
                  title="Actualiser la synthèse"
                >
                  <RefreshCw size={14} className={loadingSynthese ? 'animate-spin' : ''} />
                </button>
              </div>
            </div>

            <div className="p-6">
              {loadingSynthese ? (
                <p className="text-[14px] text-[var(--text-2)]">Évaluation et génération en cours…</p>
              ) : synthese ? (
                <div>
                  <p className="text-[20px] font-medium leading-[1.6] tracking-[-0.3px] text-[var(--text)]">
                    {synthese.texte}
                  </p>
                  <div className="mt-4 flex flex-wrap gap-4 text-[13px] text-[var(--text-2)] border-t border-[var(--border)] pt-4">
                    <span>
                      Présents : <strong>{synthese.chiffres.presents}</strong> / {synthese.chiffres.eleves_total}
                    </span>
                    <span>
                      Retards au portail : <strong>{synthese.chiffres.retards_portail}</strong>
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
                <p className="text-[14px] text-[var(--text-2)]">Aucune synthèse disponible pour cette journée.</p>
              )}
            </div>
          </section>

          {/* Métriques épurées */}
          {synthese && (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <section className="card p-5">
                <div className="flex items-center justify-between text-[13px] text-[var(--text-2)]">
                  <span>Élèves présents</span>
                  <Users size={16} />
                </div>
                <div className="my-3 text-[24px] font-semibold tracking-tight text-[var(--text)]">
                  {synthese.chiffres.presents}
                  <span className="ml-1 text-[14px] font-normal text-[var(--text-2)]">
                    / {synthese.chiffres.eleves_total}
                  </span>
                </div>
                <p className="text-[12px] text-[var(--text-2)]">
                  {synthese.chiffres.eleves_total - synthese.chiffres.presents} absent(s)
                </p>
              </section>

              <section className="card p-5">
                <div className="flex items-center justify-between text-[13px] text-[var(--text-2)]">
                  <span>Retards portail</span>
                  <Clock3 size={16} className="text-[var(--warn)]" />
                </div>
                <div className="my-3 text-[24px] font-semibold tracking-tight text-[var(--warn)]">
                  {synthese.chiffres.retards_portail}
                </div>
                <p className="text-[12px] text-[var(--text-2)]">Après fin de fenêtre d'entrée</p>
              </section>

              <section className="card p-5">
                <div className="flex items-center justify-between text-[13px] text-[var(--text-2)]">
                  <span>Sorties hors plage</span>
                  <ArrowUpRight size={16} className="text-[var(--danger)]" />
                </div>
                <div className="my-3 text-[24px] font-semibold tracking-tight text-[var(--danger)]">
                  {synthese.chiffres.sorties_hors_plage.length}
                </div>
                <p className="text-[12px] text-[var(--text-2)]">En dehors des plages prévues</p>
              </section>

              <section className="card p-5">
                <div className="flex items-center justify-between text-[13px] text-[var(--text-2)]">
                  <span>Anomalies actives</span>
                  <AlertTriangle size={16} />
                </div>
                <div className="my-3 text-[24px] font-semibold tracking-tight text-[var(--text)]">
                  {anomalies.filter((a) => a.etat === 'ouverte').length}
                </div>
                <p className="text-[12px] text-[var(--text-2)]">À traiter par l'établissement</p>
              </section>
            </div>
          )}

          {/* Tableau des récents passages */}
          <section className="card overflow-hidden">
            <div className="flex items-center justify-between px-6 py-4 border-b border-[var(--border)]">
              <h2 className="text-[16px] font-semibold">Derniers passages enregistrés</h2>
              <span className="text-[13px] text-[var(--text-2)]">{passages.length} passages</span>
            </div>

            {passages.length === 0 ? (
              <div className="p-8 text-center text-[14px] text-[var(--text-2)]">
                Aucun passage enregistré aujourd'hui.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left">
                  <thead>
                    <tr>
                      <th>Heure</th>
                      <th>Point de contrôle</th>
                      <th>Statut</th>
                      <th>Contrôle horloge</th>
                    </tr>
                  </thead>
                  <tbody>
                    {passages.slice(0, 15).map((p) => {
                      const dt = new Date(p.heure_corrigee)
                      return (
                        <tr key={p.id}>
                          <td className="mono text-[14px] font-medium text-[var(--text)]">
                            {dt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                          </td>
                          <td className="text-[14px]">Point de contrôle #{p.point_id}</td>
                          <td>
                            <Pill tone={p.statut === 'accepte' ? 'ok' : 'danger'}>
                              {p.statut === 'accepte' ? 'Validé' : `Rejeté (${p.motif_rejet || ''})`}
                            </Pill>
                          </td>
                          <td className="text-[13px]">
                            {p.horloge_suspecte ? (
                              <span className="text-[var(--warn)] font-medium">Décalage horloge corrigé</span>
                            ) : (
                              <span className="text-[var(--text-2)]">Conforme</span>
                            )}
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
      )}

      {/* VUE 2 : Élèves & Badges */}
      {activeTab === 'eleves' && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <PageTitle
              title="Élèves et Badges"
              note="Gestion du cycle de vie des badges (émission, réémission immédiate)"
            />
            <div className="relative">
              <input
                type="text"
                placeholder="Rechercher un élève…"
                value={searchEleve}
                onChange={(e) => setSearchEleve(e.target.value)}
                className="h-10 w-64 rounded-[var(--radius)] border border-[var(--border)] bg-white px-3 text-[14px] focus:border-[var(--accent)] focus:outline-none"
              />
            </div>
          </div>

          <section className="card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead>
                  <tr>
                    <th>Élève</th>
                    <th>Classe</th>
                    <th>Établissement</th>
                    <th>État</th>
                    <th className="text-right">Action badge</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredEleves.map((e) => (
                    <tr key={e.id}>
                      <td className="font-medium text-[15px] text-[var(--text)]">{e.nom}</td>
                      <td className="text-[14px] text-[var(--text-2)]">{e.classe}</td>
                      <td className="text-[14px] text-[var(--text-2)]">{e.etablissement}</td>
                      <td>
                        <Pill tone={e.etat === 'actif' ? 'ok' : 'neutral'}>{e.etat}</Pill>
                      </td>
                      <td className="text-right">
                        <Button
                          onClick={() => handleBadgeAction(e.id)}
                          className="!min-h-9 !py-1 !px-3 !text-[13px]"
                        >
                          Réémettre badge
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}

      {/* VUE 3 : Anomalies */}
      {activeTab === 'anomalies' && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <PageTitle
              title="Journal des Anomalies"
              note="Événements anormaux détectés automatiquement par le système"
            />
            <div className="flex gap-1 rounded-[var(--radius)] border border-[var(--border)] bg-white p-1">
              {(['tout', 'ouverte', 'resolue'] as const).map((filter) => (
                <button
                  key={filter}
                  onClick={() => setFilterAnomalie(filter)}
                  className={`rounded-[7px] px-3 py-1 text-[13px] font-medium capitalize transition-colors ${
                    filterAnomalie === filter
                      ? 'bg-[var(--accent-tint)] text-[var(--accent)]'
                      : 'text-[var(--text-2)] hover:bg-[var(--bg)]'
                  }`}
                >
                  {filter}
                </button>
              ))}
            </div>
          </div>

          <section className="card overflow-hidden">
            {filteredAnomalies.length === 0 ? (
              <div className="p-8 text-center text-[14px] text-[var(--text-2)]">
                Aucune anomalie enregistrée pour ce filtre.
              </div>
            ) : (
              <div className="divide-y divide-[var(--border)]">
                {filteredAnomalies.map((a) => (
                  <div key={a.id} className="p-5 flex items-center justify-between gap-4">
                    <div>
                      <p className="font-semibold text-[15px] capitalize text-[var(--text)]">
                        {a.type.replace(/_/g, ' ')}
                      </p>
                      <p className="mt-1 text-[13px] text-[var(--text-2)]">
                        Élève #{a.eleve_id} {a.point_id && `· Point #${a.point_id}`} · Date locale : {a.date_locale}
                      </p>
                    </div>
                    <Pill tone={a.etat === 'resolue' ? 'ok' : 'warn'}>
                      {a.etat === 'resolue' ? 'Résolue' : 'À examiner'}
                    </Pill>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  )
}
