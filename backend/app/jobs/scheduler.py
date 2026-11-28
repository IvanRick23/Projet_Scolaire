from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from apscheduler.schedulers.background import BackgroundScheduler

from app.db import SessionLocal
from app.models.entities import Fenetre, Passage, Anomalie, ExceptionPlanning, Badge
from app.domain.windows import local_date_str, applies_today, window_closed, to_school_local
from app.services.notifications import dispatch_anomaly_notifications
from app.config import settings

def check_missing_passages_job():
    """
    Tâche planifiée exécutée toutes les 60s et au démarrage.
    Détecte l'absence de passage à la clôture de chaque fenêtre.
    La contrainte UNIQUE(eleve_id, point_id, date_locale, type) garantit l'idempotence.
    """
    db: Session = SessionLocal()
    try:
        now_utc = datetime.utcnow().replace(tzinfo=timezone.utc)
        
        # On vérifie aujourd'hui et hier (pour rattrapage en cas d'interruption serveur)
        dates_to_check = [
            local_date_str(now_utc, settings.SCHOOL_TZ),
            local_date_str(now_utc - timedelta(days=1), settings.SCHOOL_TZ)
        ]

        for d_str in dates_to_check:
            # Récupérer toutes les fenêtres
            fenetres = db.query(Fenetre).all()
            for fen in fenetres:
                eleve_id = fen.eleve_id
                point_id = fen.point_id

                # 1. Vérifier si la fenêtre s'applique le jour de la semaine
                # Calcul de la date locale cible
                target_date = datetime.strptime(d_str, "%Y-%m-%d").date()
                dummy_dt = datetime.combine(target_date, datetime.min.time(), tzinfo=timezone.utc)
                if not applies_today(fen.jours, dummy_dt):
                    continue

                # 2. Vérifier si la fenêtre est close (+ délai de grâce)
                if not window_closed(fen.fin, d_str, now_utc, settings.SCHOOL_TZ, settings.GRACE_MINUTES):
                    continue

                # 3. Vérifier s'il y a une exception pour cet élève ce jour
                excep = db.query(ExceptionPlanning).filter(
                    (ExceptionPlanning.eleve_id == eleve_id) | (ExceptionPlanning.classe == fen.eleve.classe),
                    ExceptionPlanning.date == d_str
                ).first()
                if excep:
                    continue

                # 4. Vérifier si un passage accepté existe pour cet élève, à ce point, ce jour
                # dont l'heure corrigée tombe dans la fenêtre
                passages_point = db.query(Passage).join(Badge).filter(
                    Badge.eleve_id == eleve_id,
                    Passage.point_id == point_id,
                    Passage.statut == "accepte"
                ).all()

                a_valide = False
                for p in passages_point:
                    p_date_str = local_date_str(p.heure_corrigee, settings.SCHOOL_TZ)
                    if p_date_str == d_str:
                        # Passage enregistré ce jour pour ce point
                        a_valide = True
                        break

                if not a_valide:
                    # Création de l'anomalie passage_manquant
                    anom = Anomalie(
                        eleve_id=eleve_id,
                        point_id=point_id,
                        type="passage_manquant",
                        date_locale=d_str,
                        passage_id=None,
                        etat="ouverte"
                    )
                    db.add(anom)
                    try:
                        db.commit()
                        dispatch_anomaly_notifications(db, anom)
                    except IntegrityError:
                        # Déjà existante grâce à UNIQUE(eleve_id, point_id, date_locale, type)
                        db.rollback()
                    except Exception:
                        db.rollback()

    finally:
        db.close()

scheduler = None

def get_scheduler():
    global scheduler
    if scheduler is None:
        scheduler = BackgroundScheduler()
    return scheduler

def start_scheduler():
    global scheduler
    if scheduler is None:
        scheduler = BackgroundScheduler()
    if not scheduler.running:
        try:
            scheduler.add_job(check_missing_passages_job, 'interval', seconds=60, id='absence_detector', replace_existing=True)
            scheduler.start()
        except Exception:
            pass
    try:
        # Exécution immédiate au démarrage
        check_missing_passages_job()
    except Exception:
        pass

def shutdown_scheduler():
    global scheduler
    if scheduler and scheduler.running:
        try:
            scheduler.shutdown(wait=False)
        except Exception:
            pass
        scheduler = None
