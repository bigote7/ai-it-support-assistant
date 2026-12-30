import logging
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import securite  # noqa: E402
from app.config import Config  # noqa: E402
from app.ia import MoteurIA, creer_encodeur  # noqa: E402
from app.main import creer_application  # noqa: E402

securite.ITERATIONS = 1000  # accélère les tests
logging.getLogger("assistant").setLevel(logging.CRITICAL)

MDP = {"admin": "admin-test-123", "technicien": "tech-test-123"}


@pytest.fixture(scope="session")
def encodeur():
    return creer_encodeur("auto", Config.modele_embeddings)


@pytest.fixture
def fabrique(tmp_path, encodeur):
    def _creer(moteur=None, **options):
        params = dict(base_de_donnees=str(tmp_path / "test.db"), secret_key="secret-de-test",
                      admin_mot_de_passe=MDP["admin"], technicien_mot_de_passe=MDP["technicien"],
                      limite_active=False, donnees_demo=False)
        params.update(options)
        return TestClient(creer_application(Config(**params), moteur or MoteurIA(encodeur)))
    return _creer


@pytest.fixture
def client(fabrique):
    return fabrique()


def entete_invite(client):
    return {"Authorization": "Bearer " + client.post("/api/v1/auth/invite").json()["jeton"]}


def entete_compte(client, identifiant, mdp=None):
    r = client.post("/api/v1/auth/connexion", json={"identifiant": identifiant, "mot_de_passe": mdp or MDP[identifiant]})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["jeton"]}


@pytest.fixture
def user(client):
    return entete_invite(client)


@pytest.fixture
def tech(client):
    return entete_compte(client, "technicien")


@pytest.fixture
def admin(client):
    return entete_compte(client, "admin")
