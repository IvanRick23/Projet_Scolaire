import time
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db import get_db
from app.security.deps import require_role, get_current_user, get_owned_student
from app.models.entities import ParentEleve, Passage, Anomalie, Badge, Eleve
from app.domain.badge_code import build_code, build_totp_6digits
from app.services.params import get_system_params
from app.config import settings

router = APIRouter(tags=["Espace Parent"])

@router.get("/enfants")
def get_mes_enfants(
    user = Depends(require_role("parent")),
    db: Session = Depends(get_db)
):
    """
    Retourne la liste des enfants rattachés au parent connecté.
    """
    associations = db.query(ParentEleve).filter(ParentEleve.parent_id == user.id).all()
    return [
        {"id": a.eleve.id, "nom": a.eleve.nom, "classe": a.eleve.classe, "etablissement": a.eleve.etablissement}
        for a in associations
    ]

@router.get("/enfants/{eleve_id}/passages")
def get_enfant_passages(
    eleve_id: int,
    eleve: Eleve = Depends(get_owned_student),
    db: Session = Depends(get_db)
):
    """
    Retourne les passages acceptés de son enfant.
    Cloisonnement garanti : si l'enfant n'appartient pas au parent -> 404 (via get_owned_student).
    """
    passages = db.query(Passage).join(Badge).filter(
        Badge.eleve_id == eleve.id,
        Passage.statut == "accepte"
    ).order_by(Passage.id.desc()).all()

    return [
        {
            "id": p.id,
            "point_id": p.point_id,
            "point_libelle": p.point.libelle if p.point else None,
            "heure_corrigee": p.heure_corrigee.isoformat(),
            "statut": p.statut
        }
        for p in passages
    ]

@router.get("/enfants/{eleve_id}/anomalies")
def get_enfant_anomalies(
    eleve_id: int,
    eleve: Eleve = Depends(get_owned_student),
    db: Session = Depends(get_db)
):
    """
    Retourne les anomalies de son enfant.
    Cloisonnement garanti : si l'enfant n'appartient pas au parent -> 404.
    """
    anomalies = db.query(Anomalie).filter(
        Anomalie.eleve_id == eleve.id
    ).order_by(Anomalie.id.desc()).all()

    return [
        {
            "id": a.id,
            "point_id": a.point_id,
            "point_libelle": a.point.libelle if a.point else None,
            "type": a.type,
            "date_locale": a.date_locale,
            "etat": a.etat
        }
        for a in anomalies
    ]

@router.get("/enfants/{eleve_id}/badge/code")
def get_badge_code_for_display(
    eleve_id: int,
    eleve: Eleve = Depends(get_owned_student),
    db: Session = Depends(get_db)
):
    """
    Génère le code tournant signé dynamique pour l'affichage écran parent.
    Rafraîchissement prévu toutes les 30s.
    """
    badge = db.query(Badge).filter(Badge.eleve_id == eleve.id, Badge.etat == "actif").first()
    if not badge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"erreur": {"code": "badge_indisponible", "message": "Aucun badge actif disponible pour cet élève."}}
        )

    sys_params = get_system_params(db)
    validite_sec = sys_params.validite_code_secondes
    now_ts = int(time.time())
    code = build_code(badge.public_id, badge.secret, now_ts)
    code_court = build_totp_6digits(badge.secret, now_ts, time_step=10)
    valable_jusqu_a = now_ts + validite_sec

    return {
        "eleve_id": eleve.id,
        "public_id": badge.public_id,
        "code": code,
        "code_court": code_court,
        "valable_jusqu_a": valable_jusqu_a,
        "validite_secondes": validite_sec,
        "validite_code_court": 10
    }
