from typing import List, Dict, Any, Optional
from datetime import datetime
from app.domain.windows import in_window, to_school_local, parse_time_hhmm

def evaluate_passage_anomalies(
    passage: Dict[str, Any],
    fenetres_du_jour: List[Dict[str, Any]],
    passages_acceptes_eleve_jour: List[Dict[str, Any]],
    tz_name: str = "Africa/Douala"
) -> List[Dict[str, Any]]:
    """
    Évalue les anomalies lors de la synchronisation d'un passage accepté :
    - double_scan : même badge scanné à moins de 60s
    - hors_fenetre : point dans l'itinéraire mais en dehors de toute fenêtre du point ce jour-là
    - point_hors_itineraire : point absent de l'itinéraire de l'élève
    """
    anomalies = []
    point_id = passage["point_id"]
    corrected_dt = passage["heure_corrigee"]
    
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
                "passage_id": passage.get("id")
            })
            break # Une seule anomalie double_scan suffit

    # 2. Vérification point dans l'itinéraire
    points_itineraire = {f["point_id"] for f in fenetres_du_jour}
    if point_id not in points_itineraire:
        anomalies.append({
            "type": "point_hors_itineraire",
            "point_id": point_id,
            "passage_id": passage.get("id")
        })
    else:
        # 3. Le point est dans l'itinéraire -> vérifier si l'heure est dans une des fenêtres de ce point
        fenetres_point = [f for f in fenetres_du_jour if f["point_id"] == point_id]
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
