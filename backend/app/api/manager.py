from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Optional
from app.db import get_db
from app.security.deps import require_role
from app.models.entities import (
    Eleve, Badge, PointControle, Fenetre, Passage,
    Anomalie, JournalAudit, ExceptionPlanning, ParentEleve
)
from app.api.schemas import EleveCreate, PointControleCreate, ItineraireFenetreCreate
from app.api.schemas_params import ParametresUpdate
from app.services.badges import issue_badge, update_badge_state, audit_log
from app.services.summary import get_or_generate_summary
from app.services.params import get_system_params, update_system_params
from app.domain.windows import local_date_str
from app.config import settings

class ResolveAnomalyInput(BaseModel):
    commentaire: str = Field(..., min_length=2, max_length=500)

class ExceptionCreateInput(BaseModel):
    date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    type: str = Field(..., pattern=r"^(ferie|absence_justifiee|sortie_anticipee)$")
    eleve_id: Optional[int] = None
    classe: Optional[str] = None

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
    sys_params = get_system_params(db)
    school_tz = sys_params.fuseau_horaire
    q = db.query(Passage)
    if eleve_id:
        q = q.join(Badge).filter(Badge.eleve_id == eleve_id)
    passages = q.order_by(Passage.id.desc()).limit(limit * 3 if date else limit).all()

    result = []
    for p in passages:
        p_date = local_date_str(p.heure_corrigee, school_tz)
        if date and p_date != date:
            continue

        eleve = p.badge.eleve if (p.badge and p.badge.eleve) else None
        parents_info = []
        if eleve:
            assocs = db.query(ParentEleve).filter(ParentEleve.eleve_id == eleve.id).all()
            parents_info = [
                {"id": a.parent.id, "identifiant": a.parent.identifiant}
                for a in assocs if a.parent
            ]

        result.append({
            "id": p.id,
            "badge_id": p.badge_id,
            "eleve_id": eleve.id if eleve else None,
            "eleve_nom": eleve.nom if eleve else None,
            "eleve_classe": eleve.classe if eleve else None,
            "parents": parents_info,
            "point_id": p.point_id,
            "point_libelle": p.point.libelle if p.point else f"Point #{p.point_id}",
            "statut": p.statut,
            "motif_rejet": p.motif_rejet,
            "heure_locale": p.heure_locale.isoformat(),
            "heure_corrigee": p.heure_corrigee.isoformat(),
            "ecart_horloge_s": p.ecart_horloge_s,
            "horloge_suspecte": p.horloge_suspecte,
            "date_locale": p_date
        })
        if len(result) >= limit:
            break
    return result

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

    result = []
    for a in anomalies:
        parents_info = []
        if a.eleve:
            assocs = db.query(ParentEleve).filter(ParentEleve.eleve_id == a.eleve.id).all()
            parents_info = [
                {"id": ass.parent.id, "identifiant": ass.parent.identifiant}
                for ass in assocs if ass.parent
            ]
        result.append({
            "id": a.id,
            "eleve_id": a.eleve_id,
            "eleve_nom": a.eleve.nom if a.eleve else f"Élève #{a.eleve_id}",
            "eleve_classe": a.eleve.classe if a.eleve else None,
            "parents": parents_info,
            "point_id": a.point_id,
            "point_libelle": a.point.libelle if a.point else (f"Point #{a.point_id}" if a.point_id else None),
            "type": a.type,
            "date_locale": a.date_locale,
            "etat": a.etat,
            "commentaire_resolution": a.commentaire_resolution,
            "passage_id": a.passage_id
        })
    return result

@router.post("/anomalies/{id}/resoudre")
def resolve_anomalie(
    id: int,
    body: ResolveAnomalyInput,
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    anom = db.query(Anomalie).filter(Anomalie.id == id).first()
    if not anom:
        raise HTTPException(status_code=404, detail={"erreur": {"code": "non_trouve", "message": "Anomalie introuvable."}})
    anom.etat = "resolue"
    anom.commentaire_resolution = body.commentaire.strip()
    db.commit()
    audit_log(db, user.id, "resolution_anomalie", "anomalies", str(anom.id))
    return {
        "id": anom.id,
        "etat": anom.etat,
        "commentaire_resolution": anom.commentaire_resolution
    }

@router.get("/exceptions")
def list_exceptions(
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    exceps = db.query(ExceptionPlanning).order_by(ExceptionPlanning.date.desc()).all()
    return [
        {
            "id": e.id,
            "date": e.date,
            "type": e.type,
            "eleve_id": e.eleve_id,
            "classe": e.classe
        }
        for e in exceps
    ]

@router.post("/exceptions")
def create_exception(
    body: ExceptionCreateInput,
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    excep = ExceptionPlanning(
        date=body.date,
        type=body.type,
        eleve_id=body.eleve_id,
        classe=body.classe or None
    )
    db.add(excep)
    db.commit()
    db.refresh(excep)
    audit_log(db, user.id, "creation_exception", "exceptions", str(excep.id))
    return {
        "id": excep.id,
        "date": excep.date,
        "type": excep.type,
        "eleve_id": excep.eleve_id,
        "classe": excep.classe
    }

@router.delete("/exceptions/{id}")
def delete_exception(
    id: int,
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    excep = db.query(ExceptionPlanning).filter(ExceptionPlanning.id == id).first()
    if not excep:
        raise HTTPException(status_code=404, detail={"erreur": {"code": "non_trouve", "message": "Exception introuvable."}})
    db.delete(excep)
    db.commit()
    return {"success": True}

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
    Récupère les paramètres de configuration persistés du système.
    """
    sys_params = get_system_params(db)
    return {
        "nom_etablissement": sys_params.nom_etablissement,
        "fuseau_horaire": sys_params.fuseau_horaire,
        "delai_grace_minutes": sys_params.delai_grace_minutes,
        "validite_code_secondes": sys_params.validite_code_secondes,
        "plafond_sms_par_jour": sys_params.plafond_sms_par_jour,
        "seuil_horloge_suspecte_secondes": sys_params.seuil_horloge_suspecte_secondes,
        "ia_modele": settings.AI_MODEL,
        "ia_plafond_appels_jour": sys_params.ia_plafond_appels_jour,
        "ia_budget_quotidien": settings.AI_DAILY_BUDGET,
        "heure_bascule_entree": sys_params.heure_bascule_entree,
        "heure_bascule_sortie": sys_params.heure_bascule_sortie,
    }

@router.put("/parametres")
def update_parametres(
    params: ParametresUpdate,
    user = Depends(require_role("responsable")),
    db: Session = Depends(get_db)
):
    """
    Met à jour de manière persistante les paramètres de configuration applicatifs.
    """
    sys_params = update_system_params(db, params.model_dump(exclude_none=True))
    audit_log(db, user.id, "mise_a_jour_parametres", "parametres", "global")
    return {
        "statut": "succes",
        "message": "Paramètres enregistrés et appliqués avec succès.",
        "parametres": {
            "nom_etablissement": sys_params.nom_etablissement,
            "fuseau_horaire": sys_params.fuseau_horaire,
            "delai_grace_minutes": sys_params.delai_grace_minutes,
            "validite_code_secondes": sys_params.validite_code_secondes,
            "plafond_sms_par_jour": sys_params.plafond_sms_par_jour,
            "seuil_horloge_suspecte_secondes": sys_params.seuil_horloge_suspecte_secondes,
            "ia_plafond_appels_jour": sys_params.ia_plafond_appels_jour,
            "heure_bascule_entree": sys_params.heure_bascule_entree,
            "heure_bascule_sortie": sys_params.heure_bascule_sortie,
        }
    }
