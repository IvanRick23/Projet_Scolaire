from typing import List, Dict, Any
from app.domain.windows import to_school_local, parse_time_hhmm

def compute_numbers(
    classe: str,
    date_str: str,
    eleves_classe: List[Dict[str, Any]],
    passages_acceptes_jour: List[Dict[str, Any]],
    fenetres_jour: List[Dict[str, Any]],
    anomalies_jour: List[Dict[str, Any]],
    points_controle_map: Dict[int, Dict[str, Any]],
    tz_name: str = "Africa/Douala"
) -> Dict[str, Any]:
    """
    Calcule de manière déterministe et pure les chiffres de la synthèse.
    Aucune invention : calculs vérifiables sur les données réelles en base.
    """
    eleves_total = len(eleves_classe)
    eleves_ids = {e["id"] for e in eleves_classe}
    
    # Passages des élèves de cette classe aujourd'hui
    passages_classe = [p for p in passages_acceptes_jour if p["eleve_id"] in eleves_ids]
    
    # 1. Présents : élèves ayant au moins un passage accepté dans la journée
    eleves_presents_ids = {p["eleve_id"] for p in passages_classe}
    presents = len(eleves_presents_ids)

    # 2. Retards portail : passage sur un point type portail_entree après la fin de la fenêtre prévue
    retards_portail = 0
    sorties_hors_plage = []
    
    # Regrouper les fenêtres d'entrée par élève
    fenetres_entree_par_eleve: Dict[int, List[Dict[str, Any]]] = {}
    fenetres_sortie_par_eleve: Dict[int, List[Dict[str, Any]]] = {}
    for f in fenetres_jour:
        eid = f["eleve_id"]
        pid = f["point_id"]
        pt = points_controle_map.get(pid)
        if pt:
            if pt.get("type") == "portail_entree":
                fenetres_entree_par_eleve.setdefault(eid, []).append(f)
            elif pt.get("type") == "portail_sortie":
                fenetres_sortie_par_eleve.setdefault(eid, []).append(f)

    # Analyser les passages
    for p in passages_classe:
        pid = p["point_id"]
        pt = points_controle_map.get(pid)
        if not pt:
            continue
        
        local_dt = to_school_local(p["heure_corrigee"], tz_name)
        local_t = local_dt.time()
        time_str = local_dt.strftime("%H:%M")
        eid = p["eleve_id"]

        if pt.get("type") == "portail_entree":
            f_entrees = fenetres_entree_par_eleve.get(eid, [])
            if f_entrees:
                # Si le passage est après la fin de toutes les fenêtres d'entrée
                max_fin = max(parse_time_hhmm(f["fin"]) for f in f_entrees)
                min_debut = min(parse_time_hhmm(f["debut"]) for f in f_entrees)
                if local_t > max_fin:
                    retards_portail += 1

        elif pt.get("type") == "portail_sortie":
            f_sorties = fenetres_sortie_par_eleve.get(eid, [])
            if f_sorties:
                dans_fenetre_sortie = any(
                    parse_time_hhmm(f["debut"]) <= local_t <= parse_time_hhmm(f["fin"])
                    for f in f_sorties
                )
                if not dans_fenetre_sortie:
                    if time_str not in sorties_hors_plage:
                        sorties_hors_plage.append(time_str)

    # 3. Anomalies
    anomalies_classe = [a for a in anomalies_jour if a["eleve_id"] in eleves_ids]
    anomalies_total = len(anomalies_classe)
    par_type: Dict[str, int] = {}
    for a in anomalies_classe:
        t = a["type"]
        par_type[t] = par_type.get(t, 0) + 1

    sorties_hors_plage.sort()

    return {
        "classe": classe,
        "date": date_str,
        "presents": presents,
        "eleves_total": eleves_total,
        "retards_portail": retards_portail,
        "sorties_hors_plage": sorties_hors_plage,
        "anomalies_total": anomalies_total,
        "par_type": par_type
    }
