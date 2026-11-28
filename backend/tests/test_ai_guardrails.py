import pytest
from app.ai.cost import validate_text_numbers_against_chiffres, extract_numbers_from_text
from app.ai.template import render_template_summary

def test_ai_cost_and_strict_number_validation():
    chiffres = {
        "classe": "6eA",
        "date": "2026-11-28",
        "presents": 18,
        "eleves_total": 20,
        "retards_portail": 2,
        "sorties_hors_plage": ["14:10"],
        "anomalies_total": 3,
        "par_type": {"hors_fenetre": 1, "double_scan": 2}
    }

    # Phrase valide dont tous les nombres sont exacts
    texte_valide = "18 élèves présents sur 20, 2 retards au portail, 1 sortie hors plage à 14h10."
    assert validate_text_numbers_against_chiffres(texte_valide, chiffres) is True

    # Phrase avec hallucination (ex: 5 retards au lieu de 2)
    texte_hallucine = "18 élèves présents sur 20, 5 retards au portail, 1 sortie hors plage à 14h10."
    assert validate_text_numbers_against_chiffres(texte_hallucine, chiffres) is False

def test_template_summary_fallback():
    chiffres = {
        "presents": 15,
        "eleves_total": 20,
        "retards_portail": 1,
        "sorties_hors_plage": ["12:00"]
    }
    texte = render_template_summary(chiffres)
    assert texte == "15 élèves présents sur 20, 1 retard(s) au portail, 1 sortie(s) hors plage à 12:00."
