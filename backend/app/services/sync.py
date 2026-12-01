from datetime import datetime, timezone
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.entities import (
    Passage, Badge, PointControle, Fenetre, Anomalie,
    ExceptionPlanning, Eleve
)
from app.domain.badge_code import parse_code, verify_signature, check_freshness, verify_totp_6digits
from app.domain.clock import compute_skew, correct, is_suspect
from app.domain.windows import local_date_str
from app.domain.anomalies import evaluate_passage_anomalies
from app.services.params import get_system_params
from app.services.notifications import dispatch_anomaly_notifications

def _create_or_coalesce_anomaly(
    db: Session,
    eleve_id: int,
    point_id: int,
    anom_type: str,
    date_loc: str,
    passage_id: int | None,
    etat: str = "ouverte",
    commentaire: str | None = None,
    notify: bool = True
) -> None:
    """
    Crée une anomalie si elle n'existe pas déjà pour (eleve_id, point_id, date_locale, type).
    Évite les doublons et le spam de notifications lors de scans multiples en perte réseau.
    """
    existante = db.query(Anomalie).filter(
        Anomalie.eleve_id == eleve_id,
        Anomalie.point_id == point_id,
        Anomalie.date_locale == date_loc,
        Anomalie.type == anom_type
    ).first()
    if existante:
        return

    nouv_anom = Anomalie(
        eleve_id=eleve_id,
        point_id=point_id,
        type=anom_type,
        date_locale=date_loc,
        passage_id=passage_id,
        etat=etat,
        commentaire_resolution=commentaire
    )
    db.add(nouv_anom)
    db.flush()

    if notify and etat == "ouverte":
        try:
            dispatch_anomaly_notifications(db, nouv_anom, auto_commit=False)
        except Exception:
            pass


def process_sync_batch(db: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Traite un lot d'événements de passage (jusqu'à 200 événements max).
    1. Tri chronologique strict (FIFO : du plus ancien au plus récent) avant traitement.
    2. Chaque événement est isolé dans son propre SAVEPOINT (sous-transaction).
    3. Résolution automatique et intelligente des conflits hors-ligne.
    """
    sys_params = get_system_params(db)
    school_tz = sys_params.fuseau_horaire
    validity_sec = sys_params.validite_code_secondes
    suspect_sec = sys_params.seuil_horloge_suspecte_secondes

    appareil_id = payload.get("appareil_id")
    raw_heure_appareil = payload.get("heure_appareil")
    evenements = payload.get("evenements", [])

    try:
        heure_appareil = datetime.fromisoformat(raw_heure_appareil.replace("Z", "+00:00"))
    except Exception:
        heure_appareil = datetime.utcnow().replace(tzinfo=timezone.utc)

    server_now = datetime.utcnow().replace(tzinfo=timezone.utc)
    skew = compute_skew(server_now, heure_appareil)
    horloge_suspecte = is_suspect(skew, suspect_sec)

    # Tri chronologique FIFO (du plus ancien au plus récent)
    def _sort_key(item):
        idx, ev = item
        raw_hl = ev.get("heure_locale")
        if not raw_hl:
            return (datetime.max, idx)
        try:
            dt = datetime.fromisoformat(raw_hl.replace("Z", "+00:00"))
            if dt.tzinfo is not None:
                dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
            return (dt, idx)
        except Exception:
            return (datetime.max, idx)

    evenements_tries = [ev for _, ev in sorted(enumerate(evenements), key=_sort_key)]
    resultats = []

    for ev in evenements_tries:
        event_id = ev.get("event_id")
        code_brut = ev.get("code")
        point_id = ev.get("point_id")
        raw_hl = ev.get("heure_locale")

        if not event_id or not code_brut or not point_id or not raw_hl:
            resultats.append({
                "event_id": event_id or "inconnu",
                "statut": "rejete",
                "motif": "champs_manquants"
            })
            continue

        try:
            hl = datetime.fromisoformat(raw_hl.replace("Z", "+00:00"))
            if hl.tzinfo is not None:
                hl = hl.astimezone(timezone.utc).replace(tzinfo=None)
        except Exception:
            resultats.append({
                "event_id": event_id,
                "statut": "rejete",
                "motif": "heure_invalide"
            })
            continue

        # Sous-transaction SAVEPOINT
        savepoint = db.begin_nested()
        try:
            # 1. Vérification idempotence event_id
            existant = db.query(Passage).filter(Passage.event_id == event_id).first()
            if existant:
                savepoint.rollback()
                resultats.append({
                    "event_id": event_id,
                    "statut": "deja_recu",
                    "motif": "deja_enregistre"
                })
                continue

            # 2. Vérification existence du point de contrôle
            point = db.query(PointControle).filter(PointControle.id == point_id).first()
            if not point:
                savepoint.rollback()
                resultats.append({
                    "event_id": event_id,
                    "statut": "rejete",
                    "motif": "point_inconnu"
                })
                continue

            # 3. Correction d'horloge (heure du scan réel, indépendante du moment de reconnexion)
            heure_corrigee = correct(hl, skew)
            hc_timestamp = int(heure_corrigee.replace(tzinfo=timezone.utc).timestamp())
            date_loc = local_date_str(heure_corrigee, school_tz)

            badge = None
            code_clean = (code_brut or "").strip()

            # 4a. Vérification si saisie manuelle d'un code court à 6 chiffres (TOTP)
            if code_clean.isdigit() and len(code_clean) == 6:
                badges_actifs = db.query(Badge).filter(Badge.etat == "actif").all()
                for b_cand in badges_actifs:
                    if verify_totp_6digits(code_clean, b_cand.secret, hc_timestamp, time_step=10, window=1):
                        badge = b_cand
                        break

                if not badge:
                    rej_pass = Passage(
                        badge_id=None,
                        point_id=point_id,
                        appareil_id=appareil_id,
                        event_id=event_id,
                        heure_locale=hl,
                        heure_serveur=datetime.utcnow(),
                        heure_corrigee=heure_corrigee,
                        ecart_horloge_s=skew,
                        horloge_suspecte=horloge_suspecte,
                        code_brut=code_clean,
                        statut="rejete",
                        motif_rejet="code_invalide_ou_expire"
                    )
                    db.add(rej_pass)
                    savepoint.commit()
                    resultats.append({
                        "event_id": event_id,
                        "statut": "rejete",
                        "motif": "code_invalide_ou_expire"
                    })
                    continue

            else:
                # 4b. Parsing du code badge QR PSG1...
                try:
                    public_id, iat, sig = parse_code(code_brut)
                except ValueError:
                    rej_pass = Passage(
                        badge_id=None,
                        point_id=point_id,
                        appareil_id=appareil_id,
                        event_id=event_id,
                        heure_locale=hl,
                        heure_serveur=datetime.utcnow(),
                        heure_corrigee=heure_corrigee,
                        ecart_horloge_s=skew,
                        horloge_suspecte=horloge_suspecte,
                        code_brut=code_brut[:255] if code_brut else None,
                        statut="rejete",
                        motif_rejet="code_illisible"
                    )
                    db.add(rej_pass)
                    savepoint.commit()
                    resultats.append({
                        "event_id": event_id,
                        "statut": "rejete",
                        "motif": "code_illisible"
                    })
                    continue

                # 5. Recherche du badge
                badge = db.query(Badge).filter(Badge.public_id == public_id).first()
                if not badge:
                    rej_pass = Passage(
                        badge_id=None,
                        point_id=point_id,
                        appareil_id=appareil_id,
                        event_id=event_id,
                        heure_locale=hl,
                        heure_serveur=datetime.utcnow(),
                        heure_corrigee=heure_corrigee,
                        ecart_horloge_s=skew,
                        horloge_suspecte=horloge_suspecte,
                        code_brut=code_brut[:255],
                        statut="rejete",
                        motif_rejet="code_illisible"
                    )
                    db.add(rej_pass)
                    savepoint.commit()
                    resultats.append({
                        "event_id": event_id,
                        "statut": "rejete",
                        "motif": "code_illisible"
                    })
                    continue

                # 6. Vérification signature HMAC
                if not verify_signature(code_brut, badge.secret):
                    rej_pass = Passage(
                        badge_id=badge.id,
                        point_id=point_id,
                        appareil_id=appareil_id,
                        event_id=event_id,
                        heure_locale=hl,
                        heure_serveur=datetime.utcnow(),
                        heure_corrigee=heure_corrigee,
                        ecart_horloge_s=skew,
                        horloge_suspecte=horloge_suspecte,
                        code_brut=code_brut[:255],
                        statut="rejete",
                        motif_rejet="signature_invalide"
                    )
                    db.add(rej_pass)
                    savepoint.commit()
                    resultats.append({
                        "event_id": event_id,
                        "statut": "rejete",
                        "motif": "signature_invalide"
                    })
                    continue

                # 7. Vérification état du badge (suspendu, perdu, révoqué -> anomalie badge_non_actif)
                if badge.etat != "actif":
                    rej_pass = Passage(
                        badge_id=badge.id,
                        point_id=point_id,
                        appareil_id=appareil_id,
                        event_id=event_id,
                        heure_locale=hl,
                        heure_serveur=datetime.utcnow(),
                        heure_corrigee=heure_corrigee,
                        ecart_horloge_s=skew,
                        horloge_suspecte=horloge_suspecte,
                        code_brut=code_brut[:255],
                        statut="rejete",
                        motif_rejet="badge_non_actif"
                    )
                    db.add(rej_pass)
                    db.flush()
                    _create_or_coalesce_anomaly(
                        db, badge.eleve_id, point_id, "badge_non_actif",
                        date_loc, rej_pass.id, etat="ouverte", notify=True
                    )
                    savepoint.commit()
                    resultats.append({
                        "event_id": event_id,
                        "statut": "rejete",
                        "motif": "badge_non_actif"
                    })
                    continue

                # 8. Fraîcheur du code QR au moment du scan (heure_corrigee)
                if not check_freshness(iat, hc_timestamp, validity_seconds=validity_sec):
                    rej_pass = Passage(
                        badge_id=badge.id,
                        point_id=point_id,
                        appareil_id=appareil_id,
                        event_id=event_id,
                        heure_locale=hl,
                        heure_serveur=datetime.utcnow(),
                        heure_corrigee=heure_corrigee,
                        ecart_horloge_s=skew,
                        horloge_suspecte=horloge_suspecte,
                        code_brut=code_brut[:255],
                        statut="rejete",
                        motif_rejet="code_expire"
                    )
                    db.add(rej_pass)
                    savepoint.commit()
                    resultats.append({
                        "event_id": event_id,
                        "statut": "rejete",
                        "motif": "code_expire"
                    })
                    continue

            # 9. Anti-rejeu : un même code brut déjà utilisé
            code_deja_vu = db.query(Passage).filter(
                Passage.badge_id == badge.id,
                Passage.code_brut == code_brut,
                Passage.statut == "accepte"
            ).first()
            if code_deja_vu:
                rej_pass = Passage(
                    badge_id=badge.id,
                    point_id=point_id,
                    appareil_id=appareil_id,
                    event_id=event_id,
                    heure_locale=hl,
                    heure_serveur=datetime.utcnow(),
                    heure_corrigee=heure_corrigee,
                    ecart_horloge_s=skew,
                    horloge_suspecte=horloge_suspecte,
                    code_brut=code_brut[:255],
                    statut="rejete",
                    motif_rejet="code_deja_utilise"
                )
                db.add(rej_pass)
                savepoint.commit()
                resultats.append({
                    "event_id": event_id,
                    "statut": "rejete",
                    "motif": "code_deja_utilise"
                })
                continue

            # 10. Insertion acceptée
            nouveau_passage = Passage(
                badge_id=badge.id,
                point_id=point_id,
                appareil_id=appareil_id,
                event_id=event_id,
                heure_locale=hl,
                heure_serveur=datetime.utcnow(),
                heure_corrigee=heure_corrigee,
                ecart_horloge_s=skew,
                horloge_suspecte=horloge_suspecte,
                code_brut=code_brut[:255],
                statut="accepte",
                motif_rejet=None
            )
            db.add(nouveau_passage)
            db.flush()

            # 11. Conflit résolu automatiquement : régularisation d'un passage_manquant ouvert suite à sync tardive
            anom_manquante = db.query(Anomalie).filter(
                Anomalie.eleve_id == badge.eleve_id,
                Anomalie.point_id == point_id,
                Anomalie.date_locale == date_loc,
                Anomalie.type == "passage_manquant",
                Anomalie.etat == "ouverte"
            ).first()
            if anom_manquante:
                anom_manquante.etat = "resolue"
                anom_manquante.passage_id = nouveau_passage.id
                anom_manquante.commentaire_resolution = (
                    "Résolution automatique : passage hors-ligne synchronisé ultérieurement."
                )

            # 12. Vérifier s'il existe une exception calendrier pour ce jour (férié, absence justifiée, sortie anticipée)
            eleve_obj = db.query(Eleve).filter(Eleve.id == badge.eleve_id).first()
            excep = db.query(ExceptionPlanning).filter(
                (ExceptionPlanning.eleve_id == badge.eleve_id) |
                (ExceptionPlanning.classe == (eleve_obj.classe if eleve_obj else "")) |
                ((ExceptionPlanning.eleve_id == None) & (ExceptionPlanning.classe == None)),
                ExceptionPlanning.date == date_loc
            ).first()

            if not excep:
                fenetres = db.query(Fenetre).filter(Fenetre.eleve_id == badge.eleve_id).all()
                fenetres_list = [
                    {"point_id": f.point_id, "debut": f.debut, "fin": f.fin, "jours": f.jours}
                    for f in fenetres
                ]

                passages_jour = db.query(Passage).join(Badge).filter(
                    Badge.eleve_id == badge.eleve_id,
                    Passage.statut == "accepte"
                ).all()
                passages_jour_list = [
                    {"id": p.id, "point_id": p.point_id, "heure_corrigee": p.heure_corrigee}
                    for p in passages_jour
                    if local_date_str(p.heure_corrigee, school_tz) == date_loc
                ]

                p_dict = {
                    "id": nouveau_passage.id,
                    "point_id": point_id,
                    "heure_corrigee": heure_corrigee
                }

                nouvelles_anomalies = evaluate_passage_anomalies(
                    p_dict,
                    fenetres_list,
                    passages_jour_list,
                    school_tz
                )

                for na in nouvelles_anomalies:
                    # Résolution automatique des conflits de double scan technique (<15s sur même point)
                    if na["type"] == "double_scan" and na.get("same_point") and na.get("diff_s", 60) < 15:
                        _create_or_coalesce_anomaly(
                            db, badge.eleve_id, na["point_id"], "double_scan",
                            date_loc, nouveau_passage.id,
                            etat="resolue",
                            commentaire="Résolution automatique : double scan technique (<15s) fusionné sans alerte parent.",
                            notify=False
                        )
                    else:
                        _create_or_coalesce_anomaly(
                            db, badge.eleve_id, na["point_id"], na["type"],
                            date_loc, nouveau_passage.id,
                            etat="ouverte",
                            notify=True
                        )

            savepoint.commit()
            resultats.append({
                "event_id": event_id,
                "statut": "accepte",
                "motif": None
            })

        except IntegrityError:
            savepoint.rollback()
            resultats.append({
                "event_id": event_id,
                "statut": "deja_recu",
                "motif": "doublon_integrité"
            })
        except Exception as e:
            savepoint.rollback()
            resultats.append({
                "event_id": event_id,
                "statut": "rejete",
                "motif": f"erreur_interne: {str(e)}"
            })

    db.commit()
    return {
        "heure_serveur": server_now.isoformat(),
        "ecart_horloge_s": skew,
        "resultats": resultats
    }
