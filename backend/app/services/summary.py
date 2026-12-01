import json
import hashlib
from datetime import datetime, date
from typing import Dict, Any
from sqlalchemy.orm import Session

from app.models.entities import Synthese, AppelIA, Eleve, Passage, Fenetre, Anomalie, PointControle
from app.domain.summary_numbers import compute_numbers
from app.ai.template import render_template_summary
from app.ai.cost import validate_text_numbers_against_chiffres, compute_call_cost
from app.ai.client import call_gemini_model
from app.services.params import get_system_params
from app.config import settings

def compute_summary_footprint(chiffres: Dict[str, Any], model_name: str, prompt_version: str = "v1") -> str:
    content = json.dumps(chiffres, sort_keys=True) + model_name + prompt_version
    return hashlib.sha256(content.encode("utf-8")).hexdigest()

def get_or_generate_summary(db: Session, classe: str, date_str: str) -> Dict[str, Any]:
    """
    Orchestre la synthèse assistée avec tous les garde-fous exigés :
    1. Chiffres calculés par le code (compute_numbers).
    2. Empreinte SHA256 -> cache pour ne jamais facturer deux demandes identiques.
    3. Sans clé -> gabarit_sans_cle.
    4. Plafond journalier (appels ou budget) -> plafond.
    5. Appel modèle avec sortie contrainte JSON.
    6. Validation des nombres : non conforme -> 1 retry -> gabarit_invalide.
    7. Erreur réseau/API -> gabarit_erreur.
    8. Journalisation de chaque tentative dans appels_ia.
    """
    # Étape 1 : Récupérer les données pour le calcul
    eleves = db.query(Eleve).filter(Eleve.classe == classe).all()
    eleves_dict = [{"id": e.id, "nom": e.nom} for e in eleves]

    passages = db.query(Passage).all()
    passages_dict = []
    for p in passages:
        p_date = p.heure_corrigee.strftime("%Y-%m-%d")
        if p_date == date_str and p.statut == "accepte" and p.badge:
            passages_dict.append({
                "id": p.id,
                "eleve_id": p.badge.eleve_id,
                "point_id": p.point_id,
                "heure_corrigee": p.heure_corrigee
            })

    fenetres = db.query(Fenetre).all()
    fenetres_dict = [
        {"eleve_id": f.eleve_id, "point_id": f.point_id, "debut": f.debut, "fin": f.fin}
        for f in fenetres
    ]

    anomalies = db.query(Anomalie).filter(Anomalie.date_locale == date_str).all()
    anomalies_dict = [{"eleve_id": a.eleve_id, "type": a.type} for a in anomalies]

    points = db.query(PointControle).all()
    points_map = {pt.id: {"id": pt.id, "type": pt.type} for pt in points}

    sys_params = get_system_params(db)
    school_tz = sys_params.fuseau_horaire
    ai_call_cap = sys_params.ia_plafond_appels_jour

    # Calcul pur des chiffres
    chiffres = compute_numbers(classe, date_str, eleves_dict, passages_dict, fenetres_dict, anomalies_dict, points_map, school_tz)

    # Étape 2 : Empreinte et vérification du Cache
    empreinte = compute_summary_footprint(chiffres, settings.AI_MODEL)
    synthese_existante = db.query(Synthese).filter(
        Synthese.classe == classe,
        Synthese.date_locale == date_str,
        Synthese.empreinte == empreinte
    ).first()

    if synthese_existante:
        # Enregistrer le hit de cache dans appels_ia
        appel_cache = AppelIA(
            modele=settings.AI_MODEL,
            tokens_entree=0,
            tokens_sortie=0,
            cout_estime=0.0,
            chemin="cache",
            empreinte=empreinte
        )
        db.add(appel_cache)
        db.commit()
        return {
            "classe": classe,
            "date": date_str,
            "chiffres": json.loads(synthese_existante.chiffres_json),
            "texte": synthese_existante.texte,
            "origine": synthese_existante.origine,
            "chemin": "cache"
        }

    # Étape 3 : Vérification présence clé API
    if not settings.AI_API_KEY:
        texte_gabarit = render_template_summary(chiffres)
        appel_sans_cle = AppelIA(
            modele=settings.AI_MODEL,
            tokens_entree=0,
            tokens_sortie=0,
            cout_estime=0.0,
            chemin="gabarit_sans_cle",
            empreinte=empreinte
        )
        db.add(appel_sans_cle)
        synthese_obj = Synthese(
            classe=classe,
            date_locale=date_str,
            chiffres_json=json.dumps(chiffres),
            texte=texte_gabarit,
            origine="gabarit",
            empreinte=empreinte
        )
        db.add(synthese_obj)
        db.commit()
        return {
            "classe": classe,
            "date": date_str,
            "chiffres": chiffres,
            "texte": texte_gabarit,
            "origine": "gabarit",
            "chemin": "gabarit_sans_cle"
        }

    # Étape 4 : Vérification des plafonds journaliers
    debut_journee = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    appels_du_jour = db.query(AppelIA).filter(
        AppelIA.horodatage >= debut_journee,
        AppelIA.chemin.in_(["modele", "retry_puis_modele"])
    ).all()

    nb_appels = len(appels_du_jour)
    budget_consomme = sum(a.cout_estime for a in appels_du_jour)

    if nb_appels >= ai_call_cap or budget_consomme >= settings.AI_DAILY_BUDGET:
        texte_gabarit = render_template_summary(chiffres)
        appel_plafond = AppelIA(
            modele=settings.AI_MODEL,
            tokens_entree=0,
            tokens_sortie=0,
            cout_estime=0.0,
            chemin="plafond",
            empreinte=empreinte
        )
        db.add(appel_plafond)
        synthese_obj = Synthese(
            classe=classe,
            date_locale=date_str,
            chiffres_json=json.dumps(chiffres),
            texte=texte_gabarit,
            origine="gabarit",
            empreinte=empreinte
        )
        db.add(synthese_obj)
        db.commit()
        return {
            "classe": classe,
            "date": date_str,
            "chiffres": chiffres,
            "texte": texte_gabarit,
            "origine": "gabarit",
            "chemin": "plafond",
            "message": "Plafond quotidien d'appels IA atteint."
        }

    # Étape 5 & 6 : Appel au modèle et garde-fous
    texte_final = None
    origine_finale = "modele"
    chemin_final = "modele"
    tokens_in_total = 0
    tokens_out_total = 0

    for tentative in range(2): # max 1 essai + 1 retry
        try:
            schema_out, tin, tout = call_gemini_model(chiffres)
            tokens_in_total += tin
            tokens_out_total += tout

            # Garde-fou anti-hallucination chiffrée
            if validate_text_numbers_against_chiffres(schema_out.texte, chiffres):
                texte_final = schema_out.texte
                chemin_final = "modele" if tentative == 0 else "retry_puis_modele"
                break
            else:
                # Nombre inventé
                if tentative == 1:
                    # Échec du retry -> repli gabarit
                    chemin_final = "gabarit_invalide"
                    texte_final = render_template_summary(chiffres)
                    origine_finale = "gabarit"
        except Exception:
            if tentative == 1:
                chemin_final = "gabarit_erreur"
                texte_final = render_template_summary(chiffres)
                origine_finale = "gabarit"

    if not texte_final:
        chemin_final = "gabarit_erreur"
        texte_final = render_template_summary(chiffres)
        origine_finale = "gabarit"

    cout_estime = compute_call_cost(
        tokens_in_total,
        tokens_out_total,
        settings.AI_PRICE_IN_PER_MTOK,
        settings.AI_PRICE_OUT_PER_MTOK
    )

    # Journalisation
    journal_appel = AppelIA(
        modele=settings.AI_MODEL,
        tokens_entree=tokens_in_total,
        tokens_sortie=tokens_out_total,
        cout_estime=cout_estime,
        chemin=chemin_final,
        empreinte=empreinte
    )
    db.add(journal_appel)

    # Sauvegarde synthèse
    synthese_obj = Synthese(
        classe=classe,
        date_locale=date_str,
        chiffres_json=json.dumps(chiffres),
        texte=texte_final,
        origine=origine_finale,
        empreinte=empreinte
    )
    db.add(synthese_obj)
    db.commit()

    return {
        "classe": classe,
        "date": date_str,
        "chiffres": chiffres,
        "texte": texte_final,
        "origine": origine_finale,
        "chemin": chemin_final
    }
