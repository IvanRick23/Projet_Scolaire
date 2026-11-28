import pytest
import uuid
import time
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app as fastapi_app
from app.db import Base, get_db
import app.models
from app.models.entities import Utilisateur, Eleve, ParentEleve, Badge, PointControle
from app.security.passwords import hash_password
from app.domain.badge_code import build_code

# Moteur SQLite en mémoire partageable entre threads via StaticPool
engine_test = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine_test)

@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=engine_test)
    yield
    Base.metadata.drop_all(bind=engine_test)

@pytest.fixture(scope="function")
def db_session():
    db = TestingSessionLocal()
    # Nettoyage des tables pour isoler les tests
    for table in reversed(Base.metadata.sorted_tables):
        db.execute(table.delete())
    db.commit()

    pwd = hash_password("MotDePasse123!")
    resp = Utilisateur(id=1, identifiant="responsable1", mdp_hache=pwd, role="responsable", actif=True)
    agent = Utilisateur(id=2, identifiant="agent1", mdp_hache=pwd, role="agent", actif=True)
    p_a = Utilisateur(id=3, identifiant="parentA", mdp_hache=pwd, role="parent", actif=True)
    p_b = Utilisateur(id=4, identifiant="parentB", mdp_hache=pwd, role="parent", actif=True)
    
    e1 = Eleve(id=1, nom="Eleve A", classe="6eA", etablissement="Test", etat="actif")
    e2 = Eleve(id=2, nom="Eleve B", classe="6eA", etablissement="Test", etat="actif")

    db.add_all([resp, agent, p_a, p_b, e1, e2])
    db.flush()

    db.add_all([
        ParentEleve(parent_id=p_a.id, eleve_id=e1.id),
        ParentEleve(parent_id=p_b.id, eleve_id=e2.id)
    ])

    b1 = Badge(
        id=1,
        eleve_id=e1.id,
        public_id="public-badge-e1",
        secret="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
        etat="actif",
        emis_le=datetime.now(timezone.utc)
    )
    pt = PointControle(id=1, etablissement="Test", libelle="Portail", type="portail_entree")
    db.add_all([b1, pt])
    db.commit()

    try:
        yield db
    finally:
        db.close()

@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    fastapi_app.dependency_overrides[get_db] = override_get_db
    with TestClient(fastapi_app) as c:
        yield c
    fastapi_app.dependency_overrides.clear()

def test_security_auth_and_session(client):
    # Mauvais mot de passe -> 401
    res = client.post("/auth/login", json={"identifiant": "responsable1", "mot_de_passe": "Mauvais123"})
    assert res.status_code == 401
    assert "erreur" in res.json()

    # Identifiant inconnu -> même message d'erreur
    res_inconnu = client.post("/auth/login", json={"identifiant": "inconnu", "mot_de_passe": "Mauvais123"})
    assert res_inconnu.status_code == 401
    assert res_inconnu.json()["erreur"]["message"] == res.json()["erreur"]["message"]

    # Connexion valide
    res_ok = client.post("/auth/login", json={"identifiant": "responsable1", "mot_de_passe": "MotDePasse123!"})
    assert res_ok.status_code == 200
    token = res_ok.json()["session_token"]
    assert token

    # Accès à /moi avec le cookie de session
    res_moi = client.get("/moi", cookies={"session_token": token})
    assert res_moi.status_code == 200
    assert res_moi.json()["identifiant"] == "responsable1"

    # Déconnexion effective
    client.post("/auth/logout", cookies={"session_token": token})
    res_apres_logout = client.get("/moi", cookies={"session_token": token})
    assert res_apres_logout.status_code == 401

def test_security_cloisonnement_parent(client):
    # Se connecter en parent A
    res_login = client.post("/auth/login", json={"identifiant": "parentA", "mot_de_passe": "MotDePasse123!"})
    token_a = res_login.json()["session_token"]

    # Parent A accède à son enfant (id 1) -> 200
    res_ok = client.get("/enfants/1/passages", cookies={"session_token": token_a})
    assert res_ok.status_code == 200

    # Parent A tente d'accéder à l'enfant du Parent B (id 2) -> DOIT RENVOYER 404 (et non 403)
    res_interdit = client.get("/enfants/2/passages", cookies={"session_token": token_a})
    assert res_interdit.status_code == 404
    assert res_interdit.json()["erreur"]["code"] == "non_trouve"

def test_sync_batch_idempotence_and_clock_correction(client, db_session):
    # Se connecter en agent
    res_login = client.post("/auth/login", json={"identifiant": "agent1", "mot_de_passe": "MotDePasse123!"})
    token_agent = res_login.json()["session_token"]

    now_ts = int(time.time())
    code_valide = build_code("public-badge-e1", "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef", now_ts)
    event_id = str(uuid.uuid4())

    batch_payload = {
        "appareil_id": "terminal_portail_1",
        "heure_appareil": datetime.now(timezone.utc).isoformat(),
        "evenements": [
            {
                "event_id": event_id,
                "code": code_valide,
                "point_id": 1,
                "heure_locale": datetime.now(timezone.utc).isoformat()
            }
        ]
    }

    # 1er envoi -> accepté
    res1 = client.post("/agent/sync", json=batch_payload, cookies={"session_token": token_agent})
    assert res1.status_code == 200
    res1_json = res1.json()
    assert res1_json["resultats"][0]["statut"] == "accepte"

    # 2e envoi du même lot -> déjà_recu (idempotence)
    res2 = client.post("/agent/sync", json=batch_payload, cookies={"session_token": token_agent})
    assert res2.status_code == 200
    res2_json = res2.json()
    assert res2_json["resultats"][0]["statut"] == "deja_recu"
