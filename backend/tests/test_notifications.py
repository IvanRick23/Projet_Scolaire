"""
Tests unitaires — API Notifications et compteur de non-lues.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from datetime import datetime, timezone
from app.main import app as fastapi_app
from app.db import get_db
from app.models.entities import Base, Utilisateur, Anomalie, MessageSortant, Eleve
from app.security.passwords import hash_password

SQLALCHEMY_TEST_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="session", autouse=True)
def setup_tables():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def db_session():
    db = TestingSessionLocal()
    # Nettoyer les tables avant chaque test
    for table in reversed(Base.metadata.sorted_tables):
        db.execute(table.delete())
    db.commit()

    pwd = hash_password("secret123")

    parent = Utilisateur(
        id=10,
        identifiant="parent_notif",
        mdp_hache=pwd,
        role="parent",
        actif=True,
    )
    responsable = Utilisateur(
        id=11,
        identifiant="resp_notif",
        mdp_hache=pwd,
        role="responsable",
        actif=True,
    )
    db.add_all([parent, responsable])
    db.flush()

    eleve = Eleve(
        id=100,
        nom="Kenfact Samuel",
        classe="CP",
        etablissement="École Primaire",
        etat="actif",
    )
    db.add(eleve)
    db.flush()

    anomalie = Anomalie(
        id=200,
        eleve_id=eleve.id,
        type="passage_manquant",
        date_locale="2026-11-28",
        etat="ouverte",
        cree_le=datetime.now(timezone.utc),
    )
    db.add(anomalie)
    db.flush()

    msg = MessageSortant(
        id=300,
        parent_id=parent.id,
        anomalie_id=anomalie.id,
        texte="Votre enfant Kenfact Samuel n'a pas été enregistré à l'entrée.",
        etat="emis",
        cree_le=datetime.now(timezone.utc),
    )
    db.add(msg)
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

def _login(client: TestClient, identifiant: str, password: str):
    r = client.post("/auth/login", json={"identifiant": identifiant, "mot_de_passe": password})
    assert r.status_code == 200, f"Login échoué : {r.text}"
    return r

def test_notifications_parent_liste_paginee(client):
    """
    Entrée  : parent_notif connecté, GET /notifications?page=1&limit=20
    Sortie  : 200, total >= 1, items[0] contient id/type/texte/date/lu
    """
    _login(client, "parent_notif", "secret123")
    r = client.get("/notifications?page=1&limit=20")
    assert r.status_code == 200
    data = r.json()
    assert data["page"] == 1
    assert data["limit"] == 20
    assert data["total"] >= 1
    item = data["items"][0]
    assert "id" in item
    assert "texte" in item
    assert "date" in item
    assert "lu" in item

def test_notifications_parent_compteur_non_lues(client):
    """
    Entrée  : parent_notif connecté, GET /notifications/non-lues/count
    Sortie  : 200, {non_lues: int >= 1} car le message est en état 'emis'
    """
    _login(client, "parent_notif", "secret123")
    r = client.get("/notifications/non-lues/count")
    assert r.status_code == 200
    data = r.json()
    assert "non_lues" in data
    assert isinstance(data["non_lues"], int)
    assert data["non_lues"] >= 1

def test_notifications_responsable_voit_anomalies(client):
    """
    Entrée  : resp_notif connecté, GET /notifications?page=1&limit=20
    Sortie  : 200, items de type 'anomalie', lu=False si etat='ouverte'
    """
    _login(client, "resp_notif", "secret123")
    r = client.get("/notifications?page=1&limit=20")
    assert r.status_code == 200
    data = r.json()
    assert data["total"] >= 1
    item = data["items"][0]
    assert item["type"] == "anomalie"
    assert item["lu"] is False

def test_marquer_notification_lue(client):
    """
    Entrée  : parent_notif connecté, POST /notifications/{id}/marquer-lu
    Sortie  : 200, {success: true}; le compteur redescend à 0
    """
    _login(client, "parent_notif", "secret123")
    r = client.get("/notifications?page=1&limit=20")
    notif_id = r.json()["items"][0]["id"]

    r2 = client.post(f"/notifications/{notif_id}/marquer-lu")
    assert r2.status_code == 200
    assert r2.json()["success"] is True

    r3 = client.get("/notifications/non-lues/count")
    assert r3.json()["non_lues"] == 0
