export type Role = 'agent' | 'responsable' | 'parent'

export interface User {
  id: number
  identifiant: string
  role: Role
  actif: boolean
}

export interface Eleve {
  id: number
  nom: string
  classe: string
  etablissement: string
  etat: 'actif' | 'inactif'
}

export interface PointControle {
  id: number
  etablissement: string
  libelle: string
  type: 'portail_entree' | 'portail_sortie' | 'autobus'
}

export interface ParentContact {
  id: number
  identifiant: string
}

export interface AgentConfig {
  fuseau_horaire: string
  heure_bascule_entree: string
  heure_bascule_sortie: string
  validite_code_secondes: number
  point_recommande_id?: number | null
  mode_recommande?: 'portail_entree' | 'portail_sortie'
}

export interface ExceptionPlanning {
  id: number
  date: string
  type: 'ferie' | 'absence_justifiee' | 'sortie_anticipee'
  eleve_id?: number | null
  classe?: string | null
}

export interface Passage {
  id: number
  badge_id?: number
  eleve_id?: number | null
  eleve_nom?: string
  eleve_classe?: string | null
  parents?: ParentContact[]
  point_id: number
  point_libelle?: string
  heure_locale?: string
  heure_corrigee: string
  ecart_horloge_s?: number
  date_locale?: string
  statut: 'accepte' | 'rejete'
  motif_rejet?: string
  horloge_suspecte?: boolean
}

export interface Anomalie {
  id: number
  eleve_id: number
  eleve_nom?: string
  eleve_classe?: string | null
  parents?: ParentContact[]
  point_id?: number
  point_libelle?: string
  type: 'passage_manquant' | 'hors_fenetre' | 'point_hors_itineraire' | 'double_scan' | 'badge_non_actif'
  date_locale: string
  etat: 'ouverte' | 'resolue'
  commentaire_resolution?: string | null
  passage_id?: number
}

export interface SyntheseData {
  classe: string
  date: string
  chiffres: {
    presents: number
    eleves_total: number
    retards_portail: number
    sorties_hors_plage: string[]
    anomalies_total: number
    par_type: Record<string, number>
  }
  texte: string
  origine: 'modele' | 'gabarit'
  chemin: string
  message?: string
}

export interface BadgeCodeResponse {
  eleve_id: number
  public_id: string
  code: string
  code_court?: string
  valable_jusqu_a: number
  validite_secondes: number
  validite_code_court?: number
}

export interface SyncResultItem {
  event_id: string
  statut: 'accepte' | 'deja_recu' | 'rejete'
  motif?: string | null
}

export interface SyncBatchResponse {
  heure_serveur: string
  ecart_horloge_s: number
  resultats: SyncResultItem[]
}

export interface PendingScanEvent {
  event_id: string
  code: string
  point_id: number
  point_libelle: string
  heure_locale: string
  statut?: 'en_attente' | 'accepte' | 'deja_recu' | 'rejete'
  motif?: string
}

export interface AppNotification {
  id: number
  type: string
  titre: string
  texte: string
  etat: string
  motif_non_envoi?: string | null
  date: string
  lu: boolean
}

export interface PaginatedNotifications {
  total: number
  page: number
  limit: number
  items: AppNotification[]
}
