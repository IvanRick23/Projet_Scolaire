from datetime import datetime
from sqlalchemy.orm import Session
from app.models.entities import Anomalie, MessageSortant, ParentEleve
from app.notifications.provider import FournisseurNotification
from app.notifications.fake import FakeProvider
from app.services.params import get_system_params
from app.config import settings

provider: FournisseurNotification = FakeProvider()

def format_notification_text(anomalie_type: str) -> str:
    """
    Textes par type : français neutre, sans nom de famille, sans heure précise, sans détail de santé.
    """
    if anomalie_type == "passage_manquant":
        return "Information de l'école : un passage attendu n'a pas été enregistré pour votre enfant aujourd'hui. Vous pouvez contacter l'établissement."
    elif anomalie_type == "hors_fenetre":
        return "Information de l'école : un passage de votre enfant a été enregistré en dehors de l'horaire prévu."
    elif anomalie_type == "badge_non_actif":
        return "Information de l'école : un badge qui n'est plus actif a été présenté. Merci de contacter l'établissement."
    elif anomalie_type == "double_scan":
        return "Information de l'école : une double validation de passage rapprochée a été constatée."
    else:
        return "Information de l'école : un passage inhabituel a été relevé pour votre enfant."

def dispatch_anomaly_notifications(db: Session, anomalie: Anomalie, auto_commit: bool = True):
    """
    Crée et tente d'émettre les notifications aux parents de l'élève concerné,
    en respectant le plafond quotidien de messages par élève.
    """
    parents_associations = db.query(ParentEleve).filter(ParentEleve.eleve_id == anomalie.eleve_id).all()
    if not parents_associations:
        return

    today_str = anomalie.date_locale
    texte = format_notification_text(anomalie.type)
    sys_params = get_system_params(db)
    cap = sys_params.plafond_sms_par_jour

    for assoc in parents_associations:
        parent_id = assoc.parent_id

        # Éviter tout doublon de notification pour la même anomalie et le même parent
        deja_notifie = db.query(MessageSortant).filter(
            MessageSortant.parent_id == parent_id,
            MessageSortant.anomalie_id == anomalie.id
        ).first()
        if deja_notifie:
            continue
        
        # Vérification du plafond quotidien par élève
        # On compte les messages 'emis' ou 'lu' du jour pour cet élève
        nb_emis_aujourdhui = db.query(MessageSortant).join(Anomalie).filter(
            Anomalie.eleve_id == anomalie.eleve_id,
            Anomalie.date_locale == today_str,
            MessageSortant.etat.in_(["emis", "lu"])
        ).count()

        if nb_emis_aujourdhui >= cap:
            msg = MessageSortant(
                parent_id=parent_id,
                anomalie_id=anomalie.id,
                texte=texte,
                etat="non_emis",
                motif_non_envoi="plafond_atteint",
                cree_le=datetime.utcnow()
            )
            db.add(msg)
        else:
            # Envoi via le provider
            res = provider.envoyer(destinataire=f"parent_{parent_id}", texte=texte)
            etat = "emis" if res.get("succes") else "non_emis"
            motif = None if res.get("succes") else res.get("erreur", "erreur_envoi")
            
            msg = MessageSortant(
                parent_id=parent_id,
                anomalie_id=anomalie.id,
                texte=texte,
                etat=etat,
                motif_non_envoi=motif,
                cree_le=datetime.utcnow()
            )
            db.add(msg)

    if auto_commit:
        db.commit()
    else:
        db.flush()
