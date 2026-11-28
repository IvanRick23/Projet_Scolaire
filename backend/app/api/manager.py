from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import Optional
from app.db import get_db
from app.security.deps import require_role
from app.models.entities import Eleve, Badge, PointControle, Fenetre, Passage, Anomalie, JournalAudit
from app.api.schemas import EleveCreate, PointControleCreate, ItineraireFenetreCreate
from app.api.schemas_params import ParametresUpdate
from app.services.badges import issue_badge, update_badge_state, audit_log
from app.services.summary import get_or_generate_summary
from app.config import settings

router = APIRouter(prefix="/responsable", tags=["Responsable d'établissement"])

@router.get("/eleves")
def list_eleves(
    classe: Optional[str] = None,
    limit: int = Query(100, le=100),
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    query = db.query(Eleve)
    if classe:
        query = query.filter(Eleve.classe == classe)
    eleves = query.limit(limit).all()
    return [
        {"id": e.id, "nom": e.nom, "classe": e.classe, "etablissement": e.etablissement, "etat": e.etat}
        for e in eleves
    ]

@router.post("/eleves")
def create_eleve(
    data: EleveCreate,
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    eleve = Eleve(nom=data.nom, classe=data.classe, etablissement=data.etablissement, etat="actif")
    db.add(eleve)
    db.commit()
    audit_log(db, user.id, "creation_eleve", "eleves", eleve.id)
    return {"id": eleve.id, "nom": eleve.nom, "classe": eleve.classe}

@router.post("/eleves/{id}/badge")
def create_or_reissue_badge(
    id: int,
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    eleve = db.query(Eleve).filter(Eleve.id == id).first()
    if not eleve:
        raise HTTPException(status_code=404, detail={"erreur": {"code": "non_trouve", "message": "Élève introuvable."}})
    badge = issue_badge(db, id, user.id)
    return {
        "id": badge.id,
        "eleve_id": badge.eleve_id,
        "public_id": badge.public_id,
        "etat": badge.etat,
        "emis_le": badge.emis_le.isoformat(),
        "remplace_id": badge.remplace_id
    }

@router.post("/badges/{id}/{action}")
def manage_badge_state(
    id: int,
    action: str,
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    action_map = {
        "suspendre": "suspendu",
        "reactiver": "actif",
        "perdu": "perdu",
        "revoquer": "revoque"
    }
    if action not in action_map:
        raise HTTPException(status_code=400, detail={"erreur": {"code": "action_invalide", "message": "Action inconnue."}})
    
    nouvel_etat = action_map[action]
    try:
        badge = update_badge_state(db, id, nouvel_etat, user.id)
        return {"id": badge.id, "etat": badge.etat}
    except ValueError as ve:
        raise HTTPException(status_code=409, detail={"erreur": {"code": "transition_interdite", "message": str(ve)}})

@router.get("/points")
def list_points(
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    points = db.query(PointControle).all()
    return [{"id": p.id, "etablissement": p.etablissement, "libelle": p.libelle, "type": p.type} for p in points]

@router.post("/points")
def create_point(
    data: PointControleCreate,
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    pt = PointControle(etablissement=data.etablissement, libelle=data.libelle, type=data.type)
    db.add(pt)
    db.commit()
    audit_log(db, user.id, "creation_point", "points_controle", pt.id)
    return {"id": pt.id, "libelle": pt.libelle, "type": pt.type}

@router.post("/itineraires")
def create_itineraire(
    data: ItineraireFenetreCreate,
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    fen = Fenetre(
        eleve_id=data.eleve_id,
        point_id=data.point_id,
        ordre=data.ordre,
        debut=data.debut,
        fin=data.fin,
        jours=data.jours
    )
    db.add(fen)
    db.commit()
    return {"id": fen.id, "eleve_id": fen.eleve_id, "point_id": fen.point_id, "debut": fen.debut, "fin": fen.fin}

@router.get("/passages")
def get_passages(
    date: Optional[str] = None,
    eleve_id: Optional[int] = None,
    limit: int = Query(100, le=100),
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    q = db.query(Passage)
    if eleve_id:
        q = q.join(Badge).filter(Badge.eleve_id == eleve_id)
    passages = q.order_by(Passage.id.desc()).limit(limit).all()
    return [
        {
            "id": p.id,
            "badge_id": p.badge_id,
            "point_id": p.point_id,
            "point_libelle": p.point.libelle if p.point else f"Point #{p.point_id}",
            "eleve_nom": p.badge.eleve.nom if (p.badge and p.badge.eleve) else None,
            "statut": p.statut,
            "motif_rejet": p.motif_rejet,
            "heure_corrigee": p.heure_corrigee.isoformat(),
            "horloge_suspecte": p.horloge_suspecte
        }
        for p in passages
    ]

@router.get("/anomalies")
def get_anomalies(
    date: Optional[str] = None,
    etat: Optional[str] = None,
    limit: int = Query(100, le=100),
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    q = db.query(Anomalie)
    if date:
        q = q.filter(Anomalie.date_locale == date)
    if etat:
        q = q.filter(Anomalie.etat == etat)
    anomalies = q.order_by(Anomalie.id.desc()).limit(limit).all()
    return [
        {
            "id": a.id,
            "eleve_id": a.eleve_id,
            "eleve_nom": a.eleve.nom if a.eleve else f"Élève #{a.eleve_id}",
            "point_id": a.point_id,
            "point_libelle": a.point.libelle if a.point else f"Point #{a.point_id}",
            "type": a.type,
            "date_locale": a.date_locale,
            "etat": a.etat,
            "passage_id": a.passage_id
        }
        for a in anomalies
    ]

@router.get("/synthese")
def get_synthese(
    classe: str,
    date: str,
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    summary_data = get_or_generate_summary(db, classe, date)
    audit_log(db, user.id, "consultation_synthese", "syntheses", f"{classe}_{date}")
    return summary_data

@router.get("/parametres")
def get_parametres(
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    """
    Récupère les paramètres de configuration du système.
    """
    return {
        "nom_etablissement": "Lycée Leclerc Yaoundé",
        "fuseau_horaire": settings.SCHOOL_TZ,
        "delai_grace_minutes": settings.GRACE_MINUTES,
        "validite_code_secondes": settings.CODE_VALIDITY_SECONDS,
        "plafond_sms_par_jour": settings.SMS_DAILY_CAP_PER_STUDENT,
        "seuil_horloge_suspecte_secondes": settings.CLOCK_SUSPECT_SECONDS,
        "ia_modele": settings.AI_MODEL,
        "ia_plafond_appels_jour": settings.AI_DAILY_CALL_CAP,
        "ia_budget_quotidien": settings.AI_DAILY_BUDGET
    }

@router.put("/parametres")
def update_parametres(
    params: ParametresUpdate,
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    """
    Met à jour les paramètres de configuration applicatifs.
    """
    if params.delai_grace_minutes is not None:
        settings.GRACE_MINUTES = params.delai_grace_minutes
    if params.validite_code_secondes is not None:
        settings.CODE_VALIDITY_SECONDS = params.validite_code_secondes
    if params.plafond_sms_par_jour is not None:
        settings.SMS_DAILY_CAP_PER_STUDENT = params.plafond_sms_par_jour
    if params.seuil_horloge_suspecte_secondes is not None:
        settings.CLOCK_SUSPECT_SECONDS = params.seuil_horloge_suspecte_secondes
    if params.ia_plafond_appels_jour is not None:
        settings.AI_DAILY_CALL_CAP = params.ia_plafond_appels_jour

    audit_log(db, user.id, "mise_a_jour_parametres", "parametres", "global")
    return {
        "statut": "succes",
        "message": "Paramètres mis à jour avec succès.",
        "parametres": {
            "fuseau_horaire": settings.SCHOOL_TZ,
            "delai_grace_minutes": settings.GRACE_MINUTES,
            "validite_code_secondes": settings.CODE_VALIDITY_SECONDS,
            "plafond_sms_par_jour": settings.SMS_DAILY_CAP_PER_STUDENT,
            "seuil_horloge_suspecte_secondes": settings.CLOCK_SUSPECT_SECONDS,
            "ia_plafond_appels_jour": settings.AI_DAILY_CALL_CAP
        }
    }
