from sqlalchemy.orm import Session
from app.models.entities import ParametresSysteme
from app.config import settings

def get_system_params(db: Session) -> ParametresSysteme:
    """
    Récupère l'unique ligne de configuration système (id=1),
    ou la crée avec les valeurs par défaut si elle n'existe pas encore.
    """
    params = db.query(ParametresSysteme).filter(ParametresSysteme.id == 1).first()
    if not params:
        params = ParametresSysteme(
            id=1,
            nom_etablissement="École Primaire Leclerc Yaoundé",
            fuseau_horaire=settings.SCHOOL_TZ,
            delai_grace_minutes=settings.GRACE_MINUTES,
            validite_code_secondes=settings.CODE_VALIDITY_SECONDS,
            plafond_sms_par_jour=settings.SMS_DAILY_CAP_PER_STUDENT,
            seuil_horloge_suspecte_secondes=settings.CLOCK_SUSPECT_SECONDS,
            ia_plafond_appels_jour=settings.AI_DAILY_CALL_CAP,
            heure_bascule_entree="06:00",
            heure_bascule_sortie="12:00",
        )
        db.add(params)
        db.commit()
        db.refresh(params)
    return params

def update_system_params(db: Session, updates: dict) -> ParametresSysteme:
    """
    Met à jour de façon persistante les paramètres système et synchronise
    l'objet settings en mémoire.
    """
    params = get_system_params(db)
    for key, value in updates.items():
        if value is not None and hasattr(params, key):
            setattr(params, key, value)
    db.commit()
    db.refresh(params)

    # Synchronisation avec settings en mémoire
    settings.SCHOOL_TZ = params.fuseau_horaire
    settings.GRACE_MINUTES = params.delai_grace_minutes
    settings.CODE_VALIDITY_SECONDS = params.validite_code_secondes
    settings.SMS_DAILY_CAP_PER_STUDENT = params.plafond_sms_par_jour
    settings.CLOCK_SUSPECT_SECONDS = params.seuil_horloge_suspecte_secondes
    settings.AI_DAILY_CALL_CAP = params.ia_plafond_appels_jour

    return params
