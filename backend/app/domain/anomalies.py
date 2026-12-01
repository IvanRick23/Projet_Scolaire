from typing import List, Dict, Any, Optional
from datetime import datetime
from app.domain.windows import in_window, to_school_local, parse_time_hhmm, applies_today

def evaluate_passage_anomalies(
    passage: Dict[str, Any],
    fenetres_du_jour: List[Dict[str, Any]],
    passages_acceptes_eleve_jour: List[Dict[str, Any]],
    tz_name: str = "Africa/Douala"
) -> List[Dict[str, Any]]:
    """
    Évalue les anomalies lors de la synchronisation d'un passage accepté :
    - double_scan : même badge scanné à moins de 60s (inclut diff_s pour résolution auto <15s)
    - hors_fenetre : point dans l'itinéraire mais en dehors de toute fenêtre du point ce jour-là
    - point_hors_itineraire : point absent de l'itinéraire de l'élève
    Respecte strictement le calendrier (jours d'application de la fenêtre).
    """
    anomalies = []
    point_id = passage["point_id"]
    corrected_dt = passage["heure_corrigee"]
    local_dt = to_school_local(corrected_dt, tz_name)
    
    # 1. Vérification double_scan (< 60 secondes d'un passage antérieur accepté du même badge)
    for prev in passages_acceptes_eleve_jour:
        if prev.get("id") == passage.get("id"):
            continue
        prev_dt = prev["heure_corrigee"]
        diff_s = abs((corrected_dt - prev_dt).total_seconds())
        if diff_s < 60:
            anomalies.append({
                "type": "double_scan",
                "point_id": point_id,
                "passage_id": passage.get("id"),
                "diff_s": diff_s,
                "same_point": prev.get("point_id") == point_id
            })
            break # Une seule anomalie double_scan suffit

    # Filtrer les fenêtres applicables selon le calendrier du jour (lundi=1..dimanche=7)
    fenetres_applicables = [
        f for f in fenetres_du_jour
        if not f.get("jours") or applies_today(f["jours"], local_dt)
    ]

    # 2. Vérification point dans l'itinéraire du jour
    points_itineraire = {f["point_id"] for f in fenetres_applicables}
    if point_id not in points_itineraire:
        # Si l'élève a un itinéraire configuré pour ce jour mais ce point n'en fait pas partie
        if fenetres_du_jour:
            anomalies.append({
                "type": "point_hors_itineraire",
                "point_id": point_id,
                "passage_id": passage.get("id")
            })
    else:
        # 3. Le point est dans l'itinéraire -> vérifier si l'heure est dans une des fenêtres de ce point
        fenetres_point = [f for f in fenetres_applicables if f["point_id"] == point_id]
        dans_une_fenetre = any(
            in_window(f["debut"], f["fin"], corrected_dt, tz_name)
            for f in fenetres_point
        )
        if not dans_une_fenetre:
            anomalies.append({
                "type": "hors_fenetre",
                "point_id": point_id,
                "passage_id": passage.get("id")
            })

    return anomalies
