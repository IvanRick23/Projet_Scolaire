from abc import ABC, abstractmethod
from typing import Dict, Any

class FournisseurNotification(ABC):
    @abstractmethod
    def envoyer(self, destinataire: str, texte: str) -> Dict[str, Any]:
        """
        Envoie un message au destinataire.
        Renvoie un dict avec {'succes': bool, 'details': ...}
        """
        pass
