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
  Settings,
  Save,
} from 'lucide-react'
import { Button, PageTitle, Pill } from '@/components/ui/common'
import { responsableApi } from '@/api/client'
import type { Eleve, Passage, Anomalie, SyntheseData } from '@/types'

export function ResponsableDashboardView({
  activeTab = 'today',
}: {
  activeTab?: 'today' | 'eleves' | 'anomalies' | 'parametres'
}) {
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

  // État des paramètres
  const [parametres, setParametres] = useState<any>(null)
  const [savingParams, setSavingParams] = useState(false)

  const todayStr = new Date().toISOString().split('T')[0]

  useEffect(() => {
    loadAllData()
  }, [])

  function showToast(msg: string) {
    setToast(msg)
    setTimeout(() => setToast(null), 3500)
  }

  async function loadAllData() {
    // Restaurer le cache hors-ligne s'il existe
    const cachedEleves = localStorage.getItem('schoollogs_cache_eleves')
    const cachedPassages = localStorage.getItem('schoollogs_cache_passages')
    const cachedAnomalies = localStorage.getItem('schoollogs_cache_anomalies')
    if (cachedEleves) try { setEleves(JSON.parse(cachedEleves)) } catch (e) {}
    if (cachedPassages) try { setPassages(JSON.parse(cachedPassages)) } catch (e) {}
    if (cachedAnomalies) try { setAnomalies(JSON.parse(cachedAnomalies)) } catch (e) {}

    setLoading(false)
    try {
      const [elevesData, passagesData, anomaliesData, paramsData] = await Promise.all([
        responsableApi.getEleves(),
        responsableApi.getPassages(50),
        responsableApi.getAnomalies(50),
        responsableApi.getParametres().catch(() => null),
      ])
      setEleves(elevesData)
      setPassages(passagesData)
      setAnomalies(anomaliesData)
      localStorage.setItem('schoollogs_cache_eleves', JSON.stringify(elevesData))
      localStorage.setItem('schoollogs_cache_passages', JSON.stringify(passagesData))
      localStorage.setItem('schoollogs_cache_anomalies', JSON.stringify(anomaliesData))
      if (paramsData) setParametres(paramsData)
      loadSynthese(selectedClasse)
    } catch (err: any) {
      if (!cachedEleves) {
        showToast(`Données locales indisponibles : ${err.message}`)
      }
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

  async function handleSaveParametres(e: React.FormEvent) {
    e.preventDefault()
    if (!parametres) return
    setSavingParams(true)
    try {
      await responsableApi.updateParametres({
        delai_grace_minutes: Number(parametres.delai_grace_minutes),
        validite_code_secondes: Number(parametres.validite_code_secondes),
        plafond_sms_par_jour: Number(parametres.plafond_sms_par_jour),
        seuil_horloge_suspecte_secondes: Number(parametres.seuil_horloge_suspecte_secondes),
        ia_plafond_appels_jour: Number(parametres.ia_plafond_appels_jour),
      })
      showToast('Paramètres système enregistrés avec succès.')
    } catch (err: any) {
      showToast(`Erreur de mise à jour : ${err.message}`)
    } finally {
      setSavingParams(false)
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
          {/* Header épuré responsive */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h1 className="text-[20px] sm:text-[22px] font-semibold text-[var(--text)]">Aujourd'hui</h1>
              <p className="text-[13px] sm:text-[14px] text-[var(--text-2)] mt-0.5">
                Synthèse en temps réel des flux et émargements scolaires
              </p>
            </div>
            <div className="flex items-center gap-2 self-start sm:self-auto">
              <span className="text-[13px] text-[var(--text-2)] font-medium">Classe :</span>
              <select
                value={selectedClasse}
                onChange={(e) => {
                  setSelectedClasse(e.target.value)
                  loadSynthese(e.target.value)
                }}
                className="h-9 rounded-[var(--radius)] border border-[var(--border)] bg-white px-3 text-[13px] font-medium text-[var(--text)] shadow-xs"
              >
                <option value="6eA">Classe 6eA</option>
                <option value="5eB">Classe 5eB</option>
              </select>
            </div>
          </div>

          {/* Synthèse assistée par IA avec garde-fous stricts */}
          <section className="card overflow-hidden">
            <div className="flex items-center justify-between border-b border-[var(--border)] px-5 py-3.5 bg-[var(--surface)]">
              <div className="flex items-center gap-2 font-medium text-[14px] sm:text-[15px] text-[var(--text)]">
                <span className="flex h-7 w-7 items-center justify-center rounded-md bg-[var(--accent-tint)] text-[var(--accent)]">
                  <Sparkles size={16} />
                </span>
                <span>Synthèse de journée</span>
              </div>
              <div className="flex items-center gap-2 sm:gap-3">
                {synthese && (
                  <span className="text-[11px] sm:text-[12px] text-[var(--text-2)]">
                    {synthese.origine === 'modele' ? 'Modèle IA' : 'Gabarit de repli'}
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

            <div className="p-5 sm:p-6">
              {loadingSynthese ? (
                <p className="text-[14px] text-[var(--text-2)]">Évaluation et génération en cours…</p>
              ) : synthese ? (
                <div>
                  <p className="text-[17px] sm:text-[19px] font-medium leading-[1.6] tracking-[-0.2px] text-[var(--text)]">
                    {synthese.texte}
                  </p>
                  <div className="mt-4 flex flex-wrap gap-x-4 gap-y-2 text-[12px] sm:text-[13px] text-[var(--text-2)] border-t border-[var(--border)] pt-3">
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
                      Anomalies : <strong>{synthese.chiffres.anomalies_total}</strong>
                    </span>
                  </div>
                </div>
              ) : (
                <p className="text-[14px] text-[var(--text-2)]">Aucune synthèse disponible pour cette journée.</p>
              )}
            </div>
          </section>

          {/* Métriques */}
          {synthese && (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <section className="card p-4 sm:p-5">
                <span className="text-[12px] sm:text-[13px] text-[var(--text-2)]">Présents</span>
                <div className="my-2 text-[20px] sm:text-[24px] font-semibold tracking-tight text-[var(--text)]">
                  {synthese.chiffres.presents}
                  <span className="ml-1 text-[13px] font-normal text-[var(--text-2)]">
                    / {synthese.chiffres.eleves_total}
                  </span>
                </div>
                <p className="text-[11px] sm:text-[12px] text-[var(--text-2)]">
                  {synthese.chiffres.eleves_total - synthese.chiffres.presents} absent(s)
                </p>
              </section>

              <section className="card p-4 sm:p-5">
                <span className="text-[12px] sm:text-[13px] text-[var(--text-2)]">Retards portail</span>
                <div className="my-2 text-[20px] sm:text-[24px] font-semibold tracking-tight text-[var(--warn)]">
                  {synthese.chiffres.retards_portail}
                </div>
                <p className="text-[11px] sm:text-[12px] text-[var(--text-2)]">Après fin de fenêtre</p>
              </section>

              <section className="card p-4 sm:p-5">
                <span className="text-[12px] sm:text-[13px] text-[var(--text-2)]">Sorties hors plage</span>
                <div className="my-2 text-[20px] sm:text-[24px] font-semibold tracking-tight text-[var(--danger)]">
                  {synthese.chiffres.sorties_hors_plage.length}
                </div>
                <p className="text-[11px] sm:text-[12px] text-[var(--text-2)]">Hors horaires autorisés</p>
              </section>

              <section className="card p-4 sm:p-5">
                <span className="text-[12px] sm:text-[13px] text-[var(--text-2)]">Anomalies actives</span>
                <div className="my-2 text-[20px] sm:text-[24px] font-semibold tracking-tight text-[var(--text)]">
                  {anomalies.filter((a) => a.etat === 'ouverte').length}
                </div>
                <p className="text-[11px] sm:text-[12px] text-[var(--text-2)]">À traiter</p>
              </section>
            </div>
          )}

          {/* Tableau des récents passages avec défilement fluide */}
          <section className="card overflow-hidden">
            <div className="flex items-center justify-between px-5 py-3.5 border-b border-[var(--border)]">
              <h2 className="text-[15px] font-semibold">Passages enregistrés</h2>
              <span className="text-[12px] text-[var(--text-2)]">{passages.length} au total</span>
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
                      <th>Élève</th>
                      <th>Point de contrôle</th>
                      <th>Statut</th>
                      <th className="hidden sm:table-cell">Contrôle horloge</th>
                    </tr>
                  </thead>
                  <tbody>
                    {passages.slice(0, 15).map((p) => {
                      const dt = new Date(p.heure_corrigee)
                      return (
                        <tr key={p.id}>
                          <td className="mono text-[13px] sm:text-[14px] font-medium text-[var(--text)]">
                            {dt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                          </td>
                          <td className="text-[13px] sm:text-[14px] font-medium text-[var(--text)]">
                            {p.eleve_nom || 'Élève'}
                          </td>
                          <td className="text-[13px] sm:text-[14px]">{p.point_libelle || `Point #${p.point_id}`}</td>
                          <td>
                            <Pill tone={p.statut === 'accepte' ? 'ok' : 'danger'}>
                              {p.statut === 'accepte' ? 'Validé' : `Rejeté`}
                            </Pill>
                          </td>
                          <td className="hidden sm:table-cell text-[12px]">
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
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h1 className="text-[20px] sm:text-[22px] font-semibold text-[var(--text)]">Élèves et Badges</h1>
              <p className="text-[13px] sm:text-[14px] text-[var(--text-2)] mt-0.5">
                Gestion des élèves et réémission immédiate des badges
              </p>
            </div>
            <div className="w-full sm:w-auto">
              <input
                type="text"
                placeholder="Rechercher un élève…"
                value={searchEleve}
                onChange={(e) => setSearchEleve(e.target.value)}
                className="h-10 w-full sm:w-64 rounded-[var(--radius)] border border-[var(--border)] bg-white px-3 text-[14px] focus:border-[var(--accent)] focus:outline-none"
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
                    <th className="hidden sm:table-cell">Établissement</th>
                    <th>État</th>
                    <th className="text-right">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredEleves.map((e) => (
                    <tr key={e.id}>
                      <td className="font-medium text-[14px] sm:text-[15px] text-[var(--text)]">{e.nom}</td>
                      <td className="text-[13px] sm:text-[14px] text-[var(--text-2)]">{e.classe}</td>
                      <td className="hidden sm:table-cell text-[13px] text-[var(--text-2)]">{e.etablissement}</td>
                      <td>
                        <Pill tone={e.etat === 'actif' ? 'ok' : 'neutral'}>{e.etat}</Pill>
                      </td>
                      <td className="text-right">
                        <Button
                          onClick={() => handleBadgeAction(e.id)}
                          className="!min-h-8 !py-1 !px-2.5 !text-[12px]"
                        >
                          Réémettre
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
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h1 className="text-[20px] sm:text-[22px] font-semibold text-[var(--text)]">Anomalies</h1>
              <p className="text-[13px] sm:text-[14px] text-[var(--text-2)] mt-0.5">
                Détection automatique des écarts et passages manquants
              </p>
            </div>
            <div className="flex gap-1 rounded-[var(--radius)] border border-[var(--border)] bg-white p-1 self-start sm:self-auto">
              {(['tout', 'ouverte', 'resolue'] as const).map((filter) => (
                <button
                  key={filter}
                  onClick={() => setFilterAnomalie(filter)}
                  className={`rounded-[7px] px-3 py-1 text-[12px] font-medium capitalize transition-colors ${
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
                  <div key={a.id} className="p-4 sm:p-5 flex items-center justify-between gap-4">
                    <div>
                      <p className="font-semibold text-[14px] sm:text-[15px] capitalize text-[var(--text)]">
                        {a.type.replace(/_/g, ' ')}
                      </p>
                      <p className="mt-0.5 text-[12px] sm:text-[13px] text-[var(--text-2)]">
                        {a.eleve_nom || `Élève #${a.eleve_id}`} {a.point_libelle ? `· ${a.point_libelle}` : a.point_id ? `· Point #${a.point_id}` : ''} · Date : {a.date_locale}
                      </p>
                    </div>
                    <Pill tone={a.etat === 'resolue' ? 'ok' : 'warn'}>
                      {a.etat === 'resolue' ? 'Justifiée / Résolue' : a.date_locale < todayStr ? 'Absence non justifiée' : 'À examiner'}
                    </Pill>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      )}

      {/* VUE 4 : Paramètres du système */}
      {activeTab === 'parametres' && parametres && (
        <div className="space-y-6 max-w-[800px]">
          <div>
            <h1 className="text-[20px] sm:text-[22px] font-semibold text-[var(--text)]">Paramètres du Système</h1>
            <p className="text-[13px] sm:text-[14px] text-[var(--text-2)] mt-0.5">
              Configuration opérationnelle des règles métier, délais et intelligence artificielle
            </p>
          </div>

          <form onSubmit={handleSaveParametres} className="space-y-5">
            <section className="card p-5 sm:p-6 space-y-4">
              <h2 className="text-[15px] font-semibold text-[var(--text)] border-b border-[var(--border)] pb-2.5">
                Règles de passage et sécurité
              </h2>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-[13px] font-medium text-[var(--text)] mb-1">
                    Délai de grâce absence (minutes)
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="60"
                    value={parametres.delai_grace_minutes || 10}
                    onChange={(e) =>
                      setParametres({ ...parametres, delai_grace_minutes: Number(e.target.value) })
                    }
                    className="w-full h-10 rounded-[var(--radius)] border border-[var(--border)] px-3 text-[14px]"
                  />
                  <p className="text-[11px] text-[var(--text-2)] mt-1">
                    Temps accordé après la fin d'une fenêtre avant déclenchement automatique de l'anomalie.
                  </p>
                </div>

                <div>
                  <label className="block text-[13px] font-medium text-[var(--text)] mb-1">
                    Durée de validité du code badge (secondes)
                  </label>
                  <input
                    type="number"
                    min="10"
                    max="300"
                    value={parametres.validite_code_secondes || 60}
                    onChange={(e) =>
                      setParametres({ ...parametres, validite_code_secondes: Number(e.target.value) })
                    }
                    className="w-full h-10 rounded-[var(--radius)] border border-[var(--border)] px-3 text-[14px]"
                  />
                  <p className="text-[11px] text-[var(--text-2)] mt-1">
                    Période d'acceptation du code tournant HMAC pour contrer la copie photo.
                  </p>
                </div>

                <div>
                  <label className="block text-[13px] font-medium text-[var(--text)] mb-1">
                    Plafond SMS quotidien par élève
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="10"
                    value={parametres.plafond_sms_par_jour || 2}
                    onChange={(e) =>
                      setParametres({ ...parametres, plafond_sms_par_jour: Number(e.target.value) })
                    }
                    className="w-full h-10 rounded-[var(--radius)] border border-[var(--border)] px-3 text-[14px]"
                  />
                  <p className="text-[11px] text-[var(--text-2)] mt-1">
                    Limite d'émissions de notification vers les parents par jour.
                  </p>
                </div>

                <div>
                  <label className="block text-[13px] font-medium text-[var(--text)] mb-1">
                    Seuil horloge suspecte (secondes)
                  </label>
                  <input
                    type="number"
                    min="60"
                    max="3600"
                    value={parametres.seuil_horloge_suspecte_secondes || 600}
                    onChange={(e) =>
                      setParametres({
                        ...parametres,
                        seuil_horloge_suspecte_secondes: Number(e.target.value),
                      })
                    }
                    className="w-full h-10 rounded-[var(--radius)] border border-[var(--border)] px-3 text-[14px]"
                  />
                  <p className="text-[11px] text-[var(--text-2)] mt-1">
                    Écart au-delà duquel l'horloge de l'appareil est signalée suspecte.
                  </p>
                </div>
              </div>
            </section>

            <section className="card p-5 sm:p-6 space-y-4">
              <h2 className="text-[15px] font-semibold text-[var(--text)] border-b border-[var(--border)] pb-2.5">
                Garde-fous Intelligence Artificielle
              </h2>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-[13px] font-medium text-[var(--text)] mb-1">
                    Modèle IA configuré
                  </label>
                  <input
                    type="text"
                    disabled
                    value={parametres.ia_modele || 'gemini-2.5-flash'}
                    className="w-full h-10 rounded-[var(--radius)] border border-[var(--border)] bg-[var(--bg)] px-3 text-[14px] text-[var(--text-2)] cursor-not-allowed"
                  />
                </div>

                <div>
                  <label className="block text-[13px] font-medium text-[var(--text)] mb-1">
                    Plafond d'appels IA par jour
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="500"
                    value={parametres.ia_plafond_appels_jour || 20}
                    onChange={(e) =>
                      setParametres({ ...parametres, ia_plafond_appels_jour: Number(e.target.value) })
                    }
                    className="w-full h-10 rounded-[var(--radius)] border border-[var(--border)] px-3 text-[14px]"
                  />
                  <p className="text-[11px] text-[var(--text-2)] mt-1">
                    Au-delà, repli automatique sur gabarit déterministe gratuit.
                  </p>
                </div>
              </div>
            </section>

            <Button primary type="submit" disabled={savingParams} className="!min-h-11">
              <Save size={16} />
              {savingParams ? 'Enregistrement…' : 'Enregistrer les modifications'}
            </Button>
          </form>
        </div>
      )}
    </div>
  )
}
