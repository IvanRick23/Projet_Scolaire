import json
import logging
from typing import Dict, Any, Tuple
from app.ai.schema import SyntheseAISchema
from app.config import settings

logger = logging.getLogger(__name__)

def call_gemini_model(chiffres: Dict[str, Any]) -> Tuple[SyntheseAISchema, int, int]:
    """
    Appelle le modèle Gemini avec sortie structurée JSON (SyntheseAISchema).
    Retourne (schema_valide, tokens_entree, tokens_sortie).
    """
    if not settings.AI_API_KEY:
        raise ValueError("cle_api_absente")

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.AI_API_KEY)

    prompt = f"""
Tu es l'assistant de gestion scolaire SchoolLogs pour le suivi des passages.
Rédige une phrase concise et claire (max 400 caractères) résumant la journée pour la classe {chiffres.get('classe')}.
Tu ne dois inventer aucun chiffre. Utilise strictement les données suivantes :
- Présents : {chiffres.get('presents')} sur {chiffres.get('eleves_total')}
- Retards au portail : {chiffres.get('retards_portail')}
- Sorties hors plage : {len(chiffres.get('sorties_hors_plage', []))} ({', '.join(chiffres.get('sorties_hors_plage', []))})
- Total anomalies : {chiffres.get('anomalies_total')}

Tu dois impérativement répondre au format JSON strict avec la clé "texte".
"""

    response = client.models.generate_content(
        model=settings.AI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=SyntheseAISchema,
            temperature=0.2,
        ),
    )

    text_resp = response.text
    parsed_json = json.loads(text_resp)
    result = SyntheseAISchema(**parsed_json)

    # Récupération du comptage de tokens si disponible
    tokens_in = getattr(response.usage_metadata, "prompt_token_count", 150) or 150
    tokens_out = getattr(response.usage_metadata, "candidates_token_count", 40) or 40

    return result, tokens_in, tokens_out
