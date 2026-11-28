from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.security.deps import require_role
from app.models.entities import PointControle
from app.api.schemas import SyncBatchInput
from app.services.sync import process_sync_batch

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
