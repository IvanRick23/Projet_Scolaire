from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.entities import TentativeConnexion
from app.config import settings

def is_rate_limited(db: Session, identifiant: str, ip: str) -> bool:
    """
    Vérifie si le seuil d'échecs de connexion sur les 15 dernières minutes est atteint
    soit pour cet identifiant, soit pour cette IP.
    """
    depuis = datetime.utcnow() - timedelta(minutes=15)
    
    echecs_identifiant = db.query(TentativeConnexion).filter(
        TentativeConnexion.identifiant == identifiant,
        TentativeConnexion.succes == False,
        TentativeConnexion.date >= depuis
    ).count()

    echecs_ip = db.query(TentativeConnexion).filter(
        TentativeConnexion.ip == ip,
        TentativeConnexion.succes == False,
        TentativeConnexion.date >= depuis
    ).count()

    return (echecs_identifiant >= settings.LOGIN_MAX_ATTEMPTS) or (echecs_ip >= settings.LOGIN_MAX_ATTEMPTS)

def record_attempt(db: Session, identifiant: str, ip: str, succes: bool):
    tentative = TentativeConnexion(
        identifiant=identifiant,
        ip=ip,
        succes=succes,
        date=datetime.utcnow()
    )
    db.add(tentative)
    db.commit()
