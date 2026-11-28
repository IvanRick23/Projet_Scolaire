import uuid
import secrets
from datetime import datetime, timezone
from app.db import SessionLocal, Base, engine
from app.models.entities import (
    Utilisateur, Eleve, ParentEleve, Badge, PointControle, Fenetre, Passage, Anomalie
)
from app.security.passwords import hash_password
from app.domain.badge_code import build_code

def seed_database():
    """
    Script de seed idempotent :
    - 1 responsable (resp1 / MotDePasse123!)
    - 1 agent (agent1 / MotDePasse123!)
    - 2 parents (parentA, parentB / MotDePasse123!)
    - 5 élèves (dont 2 rattachés à parentA)
    - 2 points de contrôle (portail entrée, portail sortie)
    - Des fenêtres d'itinéraires
    - 3 anomalies de types différents générées (passage_manquant, hors_fenetre, double_scan)
    """
    db = SessionLocal()
    try:
        # Nettoyage si souhaité ou vérification existence
        if db.query(Utilisateur).filter(Utilisateur.identifiant == "responsable1").first():
            print("Les données de départ existent déjà.")
            return

        mdp_commun = hash_password("MotDePasse123!")

        # Utilisateurs
        resp = Utilisateur(identifiant="responsable1", mdp_hache=mdp_commun, role="responsable", actif=True)
        agent = Utilisateur(identifiant="agent1", mdp_hache=mdp_commun, role="agent", actif=True)
        parent_a = Utilisateur(identifiant="parentA", mdp_hache=mdp_commun, role="parent", actif=True)
        parent_b = Utilisateur(identifiant="parentB", mdp_hache=mdp_commun, role="parent", actif=True)
        db.add_all([resp, agent, parent_a, parent_b])
        db.flush()

        # Points de contrôle
        p_entree = PointControle(etablissement="Lycée Leclerc", libelle="Portail Entrée", type="portail_entree")
        p_sortie = PointControle(etablissement="Lycée Leclerc", libelle="Portail Sortie", type="portail_sortie")
        db.add_all([p_entree, p_sortie])
        db.flush()

        # 5 Élèves
        e1 = Eleve(nom="Kenfack Samuel", classe="6eA", etablissement="Lycée Leclerc", etat="actif")
        e2 = Eleve(nom="Kenfack Marie", classe="6eA", etablissement="Lycée Leclerc", etat="actif")
        e3 = Eleve(nom="Ngo Mbock Jeanne", classe="6eA", etablissement="Lycée Leclerc", etat="actif")
        e4 = Eleve(nom="Abega Paul", classe="5eB", etablissement="Lycée Leclerc", etat="actif")
        e5 = Eleve(nom="Fouda Alain", classe="5eB", etablissement="Lycée Leclerc", etat="actif")
        db.add_all([e1, e2, e3, e4, e5])
        db.flush()

        # Rapprochements parents : parent_a a e1 et e2 ; parent_b a e3
        db.add_all([
            ParentEleve(parent_id=parent_a.id, eleve_id=e1.id),
            ParentEleve(parent_id=parent_a.id, eleve_id=e2.id),
            ParentEleve(parent_id=parent_b.id, eleve_id=e3.id),
        ])

        # Badges pour chaque élève
        badges = []
        for e in [e1, e2, e3, e4, e5]:
            b = Badge(
                eleve_id=e.id,
                public_id=str(uuid.uuid4()),
                secret=secrets.token_hex(32),
                etat="actif",
                emis_le=datetime.utcnow()
            )
            badges.append(b)
            db.add(b)
        db.flush()

        # Fenêtres pour les élèves (07:00-07:45 entrée, 15:30-16:15 sortie, lun-ven)
        for e in [e1, e2, e3, e4, e5]:
            f_entree = Fenetre(eleve_id=e.id, point_id=p_entree.id, ordre=1, debut="07:00", fin="07:45", jours="1,2,3,4,5")
            f_sortie = Fenetre(eleve_id=e.id, point_id=p_sortie.id, ordre=2, debut="15:30", fin="16:15", jours="1,2,3,4,5")
            db.add_all([f_entree, f_sortie])
        db.flush()

        # Générer 3 anomalies de types différents pour la démonstration
        today_str = datetime.utcnow().strftime("%Y-%m-%d")

        # 1. Anomalie : passage_manquant pour e1
        a1 = Anomalie(
            eleve_id=e1.id,
            point_id=p_entree.id,
            type="passage_manquant",
            date_locale=today_str,
            passage_id=None,
            etat="ouverte"
        )

        # 2. Anomalie : hors_fenetre pour e2 (passage validé à 10:15)
        p_hf = Passage(
            badge_id=badges[1].id,
            point_id=p_entree.id,
            appareil_id="terminal_porte_01",
            event_id=str(uuid.uuid4()),
            heure_locale=datetime(2026, 11, 28, 9, 15, 0),
            heure_serveur=datetime(2026, 11, 28, 9, 15, 0),
            heure_corrigee=datetime(2026, 11, 28, 9, 15, 0),
            ecart_horloge_s=0,
            horloge_suspecte=False,
            code_brut="PSG1.mock.code.hf",
            statut="accepte"
        )
        db.add(p_hf)
        db.flush()
        a2 = Anomalie(
            eleve_id=e2.id,
            point_id=p_entree.id,
            type="hors_fenetre",
            date_locale=today_str,
            passage_id=p_hf.id,
            etat="ouverte"
        )

        # 3. Anomalie : double_scan pour e3
        p_ds1 = Passage(
            badge_id=badges[2].id,
            point_id=p_entree.id,
            appareil_id="terminal_porte_01",
            event_id=str(uuid.uuid4()),
            heure_locale=datetime(2026, 11, 28, 6, 10, 0),
            heure_serveur=datetime(2026, 11, 28, 6, 10, 0),
            heure_corrigee=datetime(2026, 11, 28, 6, 10, 0),
            ecart_horloge_s=0,
            horloge_suspecte=False,
            code_brut="PSG1.mock.ds1",
            statut="accepte"
        )
        p_ds2 = Passage(
            badge_id=badges[2].id,
            point_id=p_entree.id,
            appareil_id="terminal_porte_01",
            event_id=str(uuid.uuid4()),
            heure_locale=datetime(2026, 11, 28, 6, 10, 20), # 20 secondes après
            heure_serveur=datetime(2026, 11, 28, 6, 10, 20),
            heure_corrigee=datetime(2026, 11, 28, 6, 10, 20),
            ecart_horloge_s=0,
            horloge_suspecte=False,
            code_brut="PSG1.mock.ds2",
            statut="accepte"
        )
        db.add_all([p_ds1, p_ds2])
        db.flush()
        a3 = Anomalie(
            eleve_id=e3.id,
            point_id=p_entree.id,
            type="double_scan",
            date_locale=today_str,
            passage_id=p_ds2.id,
            etat="ouverte"
        )

        db.add_all([a1, a2, a3])
        db.commit()
        print("Base initialisée avec succès avec les données de test.")

    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
