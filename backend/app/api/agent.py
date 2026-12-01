from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.security.deps import require_role
from app.models.entities import PointControle
from app.api.schemas import SyncBatchInput
from app.services.sync import process_sync_batch
from app.services.params import get_system_params
from app.domain.windows import local_time_str

router = APIRouter(prefix="/agent", tags=["Agent de portail"])

@router.post("/sync")
def sync_events(
    batch: SyncBatchInput,
    user = Depends(require_role("agent", "responsable")),
    db: Session = Depends(get_db)
):
    """
    Synchronise un lot de passages enregistrés hors ligne.
    Accessible par l'agent de portail.
    """
    result = process_sync_batch(db, batch.model_dump())
    return result

@router.get("/points")
def list_points(
    user = Depends(require_role("agent", "responsable")),
    db: Session = Depends(get_db)
):
    """
    Permet à l'agent de télécharger la liste des points de contrôle pour l'écran de scan.
    """
    points = db.query(PointControle).all()
    return [
        {"id": pt.id, "etablissement": pt.etablissement, "libelle": pt.libelle, "type": pt.type}
        for pt in points
    ]

@router.get("/config")
def get_agent_config(
    user = Depends(require_role("agent", "responsable")),
    db: Session = Depends(get_db)
):
    """
    Retourne la configuration dynamique du terminal agent :
    - heures de bascule automatique Entrée <-> Sortie configurées par le responsable
    - fuseau horaire et point recommandé à l'instant T
    """
    sys_params = get_system_params(db)
    now_utc = datetime.utcnow().replace(tzinfo=timezone.utc)
    now_hhmm = local_time_str(now_utc, sys_params.fuseau_horaire)

    points = db.query(PointControle).all()
    h_entree = sys_params.heure_bascule_entree
    h_sortie = sys_params.heure_bascule_sortie

    target_type = "portail_entree" if (h_entree <= now_hhmm < h_sortie) else "portail_sortie"
    recommended = next((pt for pt in points if pt.type == target_type), points[0] if points else None)

    return {
        "fuseau_horaire": sys_params.fuseau_horaire,
        "heure_bascule_entree": h_entree,
        "heure_bascule_sortie": h_sortie,
        "validite_code_secondes": sys_params.validite_code_secondes,
        "point_recommande_id": recommended.id if recommended else None,
        "mode_recommande": target_type,
    }
