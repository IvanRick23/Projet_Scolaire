from typing import Dict, Any
from app.notifications.provider import FournisseurNotification

class FakeProvider(FournisseurNotification):
    """
    Fournisseur simulé qui valide l'envoi de notification
    sans dépendance réseau externe.
    """
    def envoyer(self, destinataire: str, texte: str) -> Dict[str, Any]:
        return {
            "succes": True,
            "provider_message_id": "simulated_sms_12345",
            "statut": "emis"
        }
