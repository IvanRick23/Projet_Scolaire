from pydantic import BaseModel, Field

class SyntheseAISchema(BaseModel):
    texte: str = Field(..., max_length=400, description="Synthèse concise de la journée pour la classe")
