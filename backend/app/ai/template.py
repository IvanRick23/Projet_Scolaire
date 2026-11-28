from typing import Dict, Any

def render_template_summary(chiffres: Dict[str, Any]) -> str:
    """
    Gabarit sec mais exact, servant de solution de repli :
    « {presents} élèves présents sur {eleves_total}, {retards_portail} retard(s) au portail, {n} sortie(s) hors plage {liste_heures} »
    """
    presents = chiffres.get("presents", 0)
    total = chiffres.get("eleves_total", 0)
    retards = chiffres.get("retards_portail", 0)
    sorties = chiffres.get("sorties_hors_plage", [])
    
    nb_sorties = len(sorties)
    if nb_sorties > 0:
        details_sorties = f" à {', '.join(sorties)}"
    else:
        details_sorties = ""

    return f"{presents} élèves présents sur {total}, {retards} retard(s) au portail, {nb_sorties} sortie(s) hors plage{details_sorties}."
