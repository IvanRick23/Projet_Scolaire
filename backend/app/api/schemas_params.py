from pydantic import BaseModel, Field
from typing import Optional

class ParametresUpdate(BaseModel):
    nom_etablissement: Optional[str] = Field(None, max_length=150)
    fuseau_horaire: Optional[str] = Field(None, max_length=50)
    delai_grace_minutes: Optional[int] = Field(None, ge=0, le=60)
    validite_code_secondes: Optional[int] = Field(None, ge=10, le=300)
    plafond_sms_par_jour: Optional[int] = Field(None, ge=0, le=10)
    seuil_horloge_suspecte_secondes: Optional[int] = Field(None, ge=60, le=3600)
    ia_plafond_appels_jour: Optional[int] = Field(None, ge=0, le=500)
    heure_bascule_entree: Optional[str] = Field(None, pattern=r"^\d{2}:\d{2}$")
    heure_bascule_sortie: Optional[str] = Field(None, pattern=r"^\d{2}:\d{2}$")
