from datetime import datetime, timezone
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.entities import Passage, Badge, PointControle, Fenetre, Anomalie, MessageSortant, ParentEleve
from app.domain.badge_code import parse_code, verify_signature, check_freshness, verify_totp_6digits
from app.domain.clock import compute_skew, correct, is_suspect
from app.domain.windows import local_date_str, applies_today
from app.domain.anomalies import evaluate_passage_anomalies
from app.config import settings

def process_sync_batch(db: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Traite un lot d'événements de passage (jusqu'à 200 événements max).
    Chaque événement est traité dans son propre SAVEPOINT (sous-transaction)
    pour garantir qu'un échec sur un événement ne fait pas échouer les autres.
    """
    appareil_id = payload.get("appareil_id")
    raw_heure_appareil = payload.get("heure_appareil")
    evenements = payload.get("evenements", [])

    try:
        heure_appareil = datetime.fromisoformat(raw_heure_appareil.replace("Z", "+00:00"))
    except Exception:
        heure_appareil = datetime.utcnow().replace(tzinfo=timezone.utc)

    server_now = datetime.utcnow().replace(tzinfo=timezone.utc)
    skew = compute_skew(server_now, heure_appareil)
    horloge_suspecte = is_suspect(skew, settings.CLOCK_SUSPECT_SECONDS)

    resultats = []

    for ev in evenements:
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

        # Sous-transaction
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

            # 3. Correction d'horloge
            heure_corrigee = correct(hl, skew)
            hc_timestamp = int(heure_corrigee.replace(tzinfo=timezone.utc).timestamp())

            is_totp_code = False
            badge = None

            # 4. Vérification si saisie manuelle d'un code court à 6 chiffres
            code_clean = (code_brut or "").strip()
            if code_clean.isdigit() and len(code_clean) == 6:
                # Recherche parmi les badges actifs quel badge correspond à ce TOTP 6 chiffres
                badges_actifs = db.query(Badge).filter(Badge.etat == "actif").all()
                for b_cand in badges_actifs:
                    if verify_totp_6digits(code_clean, b_cand.secret, hc_timestamp, time_step=10, window=1):
                        badge = b_cand
                        is_totp_code = True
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

                # 8. Fraîcheur du code QR
                if not check_freshness(iat, hc_timestamp, validity_seconds=25):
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

            # 11. Résolution éventuelle d'un passage_manquant
            date_loc = local_date_str(heure_corrigee, settings.SCHOOL_TZ)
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

            # 12. Détection d'anomalies en direct (double_scan, hors_fenetre, point_hors_itineraire)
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
                settings.SCHOOL_TZ
            )

            for na in nouvelles_anomalies:
                nouv_anom = Anomalie(
                    eleve_id=badge.eleve_id,
                    point_id=na["point_id"],
                    type=na["type"],
                    date_locale=date_loc,
                    passage_id=nouveau_passage.id,
                    etat="ouverte"
                )
                db.add(nouv_anom)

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
                "motif": str(e)
            })

    db.commit()

    return {
        "heure_serveur": server_now.isoformat(),
        "ecart_horloge_s": skew,
        "resultats": resultats
    }
