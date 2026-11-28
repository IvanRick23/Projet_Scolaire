"""
API Notifications — SchoolLogs
Endpoints paginés côté serveur pour les notifications par rôle.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.db import get_db
from app.security.deps import get_current_user
from app.models.entities import Utilisateur, MessageSortant, Anomalie, ParentEleve, Eleve

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
def get_notifications(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Retourne les notifications paginées selon le rôle connecté.

    - **parent** : messages_sortants où parent_id == user.id
    - **responsable** : toutes les anomalies ouvertes (vue de gestion)
    - **agent** : liste vide (pas de notifications personnelles)

    Entrée  : token session valide + query params page/limit
    Sortie  : {total, page, limit, items[]}
    """
    offset = (page - 1) * limit

    if user.role == "parent":
        q = db.query(MessageSortant).filter(MessageSortant.parent_id == user.id)
        total = q.count()
        rows = q.order_by(MessageSortant.id.desc()).offset(offset).limit(limit).all()
        items = [
            {
                "id": m.id,
                "type": "message",
                "titre": "Alerte passage",
                "texte": m.texte,
                "etat": m.etat,
                "motif_non_envoi": m.motif_non_envoi,
                "date": m.cree_le.isoformat(),
                "lu": m.etat != "emis",
            }
            for m in rows
        ]

    elif user.role == "responsable":
        q = db.query(Anomalie)
        total = q.count()
        rows = q.order_by(Anomalie.id.desc()).offset(offset).limit(limit).all()
        items = [
            {
                "id": a.id,
                "type": "anomalie",
                "titre": f"Anomalie — {a.type.replace('_', ' ').capitalize()}",
                "texte": f"Anomalie de type {a.type} détectée",
                "etat": a.etat,
                "motif_non_envoi": None,
                "date": a.cree_le.isoformat(),
                "lu": a.etat != "ouverte",
            }
            for a in rows
        ]

    else:
        # Agent : pas de notifications personnelles
        return {"total": 0, "page": page, "limit": limit, "items": []}

    return {"total": total, "page": page, "limit": limit, "items": items}


@router.post("/{notif_id}/marquer-lu")
def marquer_notification_lue(
    notif_id: int,
    user: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Marque une notification comme lue.

    - Pour un parent : passe MessageSortant.etat de 'emis' à 'lu'
    - Pour un responsable : passe Anomalie.etat de 'ouverte' à 'en_traitement'

    Entrée  : notif_id (int), session valide
    Sortie  : {success: true}
    """
    if user.role == "parent":
        msg = db.query(MessageSortant).filter(
            MessageSortant.id == notif_id,
            MessageSortant.parent_id == user.id,
        ).first()
        if msg and msg.etat == "emis":
            msg.etat = "lu"
            db.commit()
    elif user.role == "responsable":
        anomalie = db.query(Anomalie).filter(Anomalie.id == notif_id).first()
        if anomalie and anomalie.etat == "ouverte":
            anomalie.etat = "en_traitement"
            db.commit()

    return {"success": True}


@router.get("/non-lues/count")
def get_unread_count(
    user: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Pastille de notification — compteur rapide.

    Entrée  : session valide
    Sortie  : {non_lues: int}
    """
    if user.role == "parent":
        count = (
            db.query(MessageSortant)
            .filter(MessageSortant.parent_id == user.id, MessageSortant.etat == "emis")
            .count()
        )
        return {"non_lues": count}

    elif user.role == "responsable":
        count = db.query(Anomalie).filter(Anomalie.etat == "ouverte").count()
        return {"non_lues": count}

    return {"non_lues": 0}
