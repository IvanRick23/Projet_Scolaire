import re
from typing import Dict, Any, List

def extract_numbers_from_text(text: str) -> List[int]:
    """
    Extrait tous les entiers présents dans un texte (en excluant les heures type 14h10 ou 14:10).
    """
    # Remplacer les motifs d'heures (HH:MM ou HHhMM) pour ne pas confondre les minutes avec des comptages
    cleaned = re.sub(r'\b\d{1,2}[h:]\d{2}\b', ' ', text)
    matches = re.findall(r'\b\d+\b', cleaned)
    return [int(m) for m in matches]

def validate_text_numbers_against_chiffres(text: str, chiffres: Dict[str, Any]) -> bool:
    """
    Garde-fou strict « Aucune donnée inventée » :
    Vérifie que chaque nombre cité dans le texte appartient aux chiffres fournis.
    """
    nombres_texte = extract_numbers_from_text(text)
    
    # Chiffres autorisés calculés par le code
    autorises = {
        chiffres.get("presents", 0),
        chiffres.get("eleves_total", 0),
        chiffres.get("retards_portail", 0),
        len(chiffres.get("sorties_hors_plage", [])),
        chiffres.get("anomalies_total", 0)
    }
    for val in chiffres.get("par_type", {}).values():
        autorises.add(val)

    for num in nombres_texte:
        if num not in autorises:
            return False
            
    return True

def compute_call_cost(tokens_in: int, tokens_out: int, price_in_per_mtok: float, price_out_per_mtok: float) -> float:
    return (tokens_in * price_in_per_mtok / 1_000_000.0) + (tokens_out * price_out_per_mtok / 1_000_000.0)
