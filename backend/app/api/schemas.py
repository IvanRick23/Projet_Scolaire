from pydantic import BaseModel, Field
from typing import List, Optional

class LoginRequest(BaseModel):
    identifiant: str = Field(..., min_length=3, max_length=100)
    mot_de_passe: str = Field(..., min_length=1)

class UtilisateurResponse(BaseModel):
    id: int
    identifiant: str
    role: str
    actif: bool

    class Config:
        from_attributes = True

class EvenementSyncInput(BaseModel):
    event_id: str
    code: str
    point_id: int
    heure_locale: str

class SyncBatchInput(BaseModel):
    appareil_id: str
    heure_appareil: str
    evenements: List[EvenementSyncInput] = Field(..., max_length=200)

class PointControleCreate(BaseModel):
    etablissement: str
    libelle: str
    type: str # portail_entree, portail_sortie, autobus

class EleveCreate(BaseModel):
    nom: str
    classe: str
    etablissement: str

class ItineraireFenetreCreate(BaseModel):
    eleve_id: int
    point_id: int
    ordre: int = 1
    debut: str
    fin: str
    jours: str = "1,2,3,4,5"
