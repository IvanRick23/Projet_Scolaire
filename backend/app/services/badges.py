import uuid
import secrets
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session
from app.models.entities import Badge, JournalAudit

def audit_log(db: Session, utilisateur_id: Optional[int], action: str, ressource: str, ressource_id: Optional[str]):
    entry = JournalAudit(
        utilisateur_id=utilisateur_id,
        action=action,
        ressource=ressource,
        ressource_id=str(ressource_id) if ressource_id else None,
        date=datetime.utcnow()
    )
    db.add(entry)

def issue_badge(db: Session, eleve_id: int, utilisateur_id: Optional[int] = None) -> Badge:
    """
    Émet un nouveau badge actif pour un élève.
    Si un badge actif ou existant est présent, il est révoqué lors d'une réémission.
    """
    anciens = db.query(Badge).filter(Badge.eleve_id == eleve_id, Badge.etat.in_(["actif", "suspendu", "perdu"])).all()
    remplace_id = None
    if anciens:
        # On révoque l'ancien badge actif
        dernier = anciens[-1]
        remplace_id = dernier.id
        for b in anciens:
            b.etat = "revoque"
            audit_log(db, utilisateur_id, "revoquer_remplacement", "badges", b.id)

    public_id = str(uuid.uuid4())
    secret = secrets.token_hex(32)

    nouveau = Badge(
        eleve_id=eleve_id,
        public_id=public_id,
        secret=secret,
        etat="actif",
        emis_le=datetime.utcnow(),
        remplace_id=remplace_id
    )
    db.add(nouveau)
    db.flush()
    audit_log(db, utilisateur_id, "emission", "badges", nouveau.id)
    db.commit()
    return nouveau

def update_badge_state(db: Session, badge_id: int, nouvel_etat: str, utilisateur_id: Optional[int] = None) -> Badge:
    badge = db.query(Badge).filter(Badge.id == badge_id).first()
    if not badge:
        raise ValueError("badge_introuvable")

    etat_actuel = badge.etat
    # Transitions autorisées :
    # actif -> suspendu, perdu, revoque
    # suspendu -> actif, revoque
    # perdu -> revoque
    # revoque -> état final, aucune transition possible
    autorise = False
    if etat_actuel == "actif" and nouvel_etat in ["suspendu", "perdu", "revoque"]:
        autorise = True
    elif etat_actuel == "suspendu" and nouvel_etat in ["actif", "revoque"]:
        autorise = True
    elif etat_actuel == "perdu" and nouvel_etat == "revoque":
        autorise = True

    if not autorise:
        raise ValueError(f"Transition non autorisée de {etat_actuel} vers {nouvel_etat}")

    badge.etat = nouvel_etat
    audit_log(db, utilisateur_id, f"changement_etat_{nouvel_etat}", "badges", badge.id)
    db.commit()
    return badge
