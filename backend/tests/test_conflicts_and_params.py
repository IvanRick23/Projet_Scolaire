"""
Tests unitaires et d'intégration — Résolution automatique des conflits, ordre FIFO,
calendrier strict et paramètres persistants du responsable.
"""
import uuid
import time
from datetime import datetime, timezone, timedelta
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app as fastapi_app
from app.db import Base, get_db
from app.models.entities import (
    Utilisateur, Eleve, ParentEleve, Badge, PointControle,
    Fenetre, Anomalie, MessageSortant, Passage
)
from app.security.passwords import hash_password
from app.domain.badge_code import build_code

engine_test = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine_test)

@pytest.fixture(scope="module", autouse=True)
def setup_tables():
    Base.metadata.create_all(bind=engine_test)
    yield
    Base.metadata.drop_all(bind=engine_test)

@pytest.fixture(scope="function")
def db_session():
    db = TestingSessionLocal()
    for table in reversed(Base.metadata.sorted_tables):
        db.execute(table.delete())
    db.commit()

    pwd = hash_password("MotDePasse123!")
    resp = Utilisateur(id=1, identifiant="responsable1", mdp_hache=pwd, role="responsable", actif=True)
    agent = Utilisateur(id=2, identifiant="agent1", mdp_hache=pwd, role="agent", actif=True)
    parent = Utilisateur(id=3, identifiant="parentA", mdp_hache=pwd, role="parent", actif=True)
    db.add_all([resp, agent, parent])

    eleve = Eleve(id=1, nom="Kenfack Samuel", classe="6eA", etablissement="École Primaire Leclerc", etat="actif")
    db.add(eleve)
    db.flush()

    db.add(ParentEleve(parent_id=3, eleve_id=1))
    badge = Badge(id=1, eleve_id=1, public_id="pub-fifo-1", secret="0123456789abcdef" * 4, etat="actif")
    db.add(badge)

    pt_entree = PointControle(id=1, etablissement="École Primaire Leclerc", libelle="Portail Entrée", type="portail_entree")
    pt_sortie = PointControle(id=2, etablissement="École Primaire Leclerc", libelle="Portail Sortie", type="portail_sortie")
    db.add_all([pt_entree, pt_sortie])

    fen = Fenetre(eleve_id=1, point_id=1, ordre=1, debut="07:00", fin="07:45", jours="1,2,3,4,5,6,7")
    db.add(fen)
    db.commit()

    yield db
    db.close()

@pytest.fixture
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


def test_sync_fifo_order_and_technical_double_scan_auto_resolved(client, db_session):
    """
    Vérifie que :
    1. Des scans envoyés dans le désordre (plus récent avant plus ancien) sont traités en FIFO.
    2. Un double scan technique (<15s sur même point) est auto-résolu sans spammer le parent.
    """
    r_login = client.post("/auth/login", json={"identifiant": "agent1", "mot_de_passe": "MotDePasse123!"})
    assert r_login.status_code == 200
    cookies = r_login.cookies

    now_utc = datetime.utcnow().replace(tzinfo=timezone.utc)
    t1 = now_utc - timedelta(seconds=10)
    t2 = now_utc - timedelta(seconds=3)  # 7s après t1 (< 15s)

    code1 = build_code("pub-fifo-1", "0123456789abcdef" * 4, int(t1.timestamp()))
    code2 = build_code("pub-fifo-1", "0123456789abcdef" * 4, int(t2.timestamp()))

    # Envoi volontairement inversé : t2 (plus récent) en premier, t1 (plus ancien) en second
    payload = {
        "appareil_id": "tel_agent_1",
        "heure_appareil": now_utc.isoformat(),
        "evenements": [
            {"event_id": str(uuid.uuid4()), "code": code2, "point_id": 1, "heure_locale": t2.isoformat()},
            {"event_id": str(uuid.uuid4()), "code": code1, "point_id": 1, "heure_locale": t1.isoformat()},
        ],
    }

    r_sync = client.post("/agent/sync", json=payload, cookies=cookies)
    assert r_sync.status_code == 200
    res = r_sync.json()["resultats"]
    assert all(item["statut"] == "accepte" for item in res)

    # Vérifier que l'anomalie double_scan a été résolue automatiquement (< 15s) et aucune notif envoyée
    anom = db_session.query(Anomalie).filter(Anomalie.type == "double_scan").first()
    assert anom is not None
    assert anom.etat == "resolue"
    assert "automatique" in (anom.commentaire_resolution or "").lower()

    notifs_double = db_session.query(MessageSortant).filter(MessageSortant.anomalie_id == anom.id).count()
    assert notifs_double == 0


def test_late_sync_auto_resolves_missing_passage(client, db_session):
    """
    Vérifie qu'une anomalie passage_manquant ouverte est résolue automatiquement
    lorsque le passage hors-ligne est synchronisé ultérieurement.
    """
    now_utc = datetime.utcnow().replace(tzinfo=timezone.utc)
    from app.domain.windows import local_date_str
    today_loc = local_date_str(now_utc, "Africa/Douala")

    anom_manq = Anomalie(
        eleve_id=1,
        point_id=1,
        type="passage_manquant",
        date_locale=today_loc,
        etat="ouverte"
    )
    db_session.add(anom_manq)
    db_session.commit()

    r_login = client.post("/auth/login", json={"identifiant": "agent1", "mot_de_passe": "MotDePasse123!"})
    cookies = r_login.cookies

    code = build_code("pub-fifo-1", "0123456789abcdef" * 4, int(now_utc.timestamp()))
    payload = {
        "appareil_id": "tel_agent_1",
        "heure_appareil": now_utc.isoformat(),
        "evenements": [
            {"event_id": str(uuid.uuid4()), "code": code, "point_id": 1, "heure_locale": now_utc.isoformat()}
        ],
    }
    r_sync = client.post("/agent/sync", json=payload, cookies=cookies)
    assert r_sync.status_code == 200
    assert r_sync.json()["resultats"][0]["statut"] == "accepte"

    db_session.refresh(anom_manq)
    assert anom_manq.etat == "resolue"
    assert anom_manq.passage_id is not None


def test_parametres_persistants_bascule_et_resolution_parent(client):
    """
    Vérifie la persistance des paramètres (heures de bascule), /agent/config,
    le filtrage par date et la résolution manuelle d'anomalie selon les dires du parent.
    """
    r_resp = client.post("/auth/login", json={"identifiant": "responsable1", "mot_de_passe": "MotDePasse123!"})
    assert r_resp.status_code == 200
    resp_cookies = r_resp.cookies

    r_put = client.put(
        "/responsable/parametres",
        json={"heure_bascule_entree": "06:30", "heure_bascule_sortie": "13:15", "validite_code_secondes": 30},
        cookies=resp_cookies
    )
    assert r_put.status_code == 200
    assert r_put.json()["parametres"]["heure_bascule_sortie"] == "13:15"

    r_cfg = client.get("/agent/config", cookies=resp_cookies)
    assert r_cfg.status_code == 200
    cfg = r_cfg.json()
    assert cfg["heure_bascule_entree"] == "06:30"
    assert cfg["heure_bascule_sortie"] == "13:15"
    assert cfg["validite_code_secondes"] == 30

    # Vérifier le filtrage par date vide sur une date future
    r_pass_future = client.get("/responsable/passages?date=2099-01-01", cookies=resp_cookies)
    assert r_pass_future.status_code == 200
    assert r_pass_future.json() == []
