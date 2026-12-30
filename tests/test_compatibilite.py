"""Cohérence entre l'appareil et le système déclarés."""

import pytest

API = "/api/v1"
TEXTE = "La mise à jour Windows échoue avec une erreur"


def declarer(client, h, **kw):
    return client.post(f"{API}/incidents", json={"description": TEXTE, **kw}, headers=h)


@pytest.mark.parametrize("equipement,systeme", [
    ("ordinateur", "windows"), ("ordinateur", "macos"), ("ordinateur", "linux"), ("ordinateur", "autre"),
    ("smartphone", "android"), ("smartphone", "ios"), ("smartphone", "autre"),
    ("imprimante", "windows"), ("peripherique", "ios"), ("autre", "autre"),
])
def test_combinaisons_valides(client, user, equipement, systeme):
    r = declarer(client, user, equipement=equipement, systeme=systeme)
    assert r.status_code == 201 and r.json()["systeme"] == systeme


@pytest.mark.parametrize("equipement,systeme", [
    ("smartphone", "windows"), ("smartphone", "macos"), ("ordinateur", "android"), ("ordinateur", "ios"),
])
def test_combinaisons_refusees(client, user, equipement, systeme):
    r = declarer(client, user, equipement=equipement, systeme=systeme)
    assert r.status_code == 422 and "ne correspond pas" in r.json()["erreur"]["details"][0]["message"]
    r = client.post(f"{API}/assistance/rechercher", headers=user,
                    json={"texte": TEXTE, "equipement": equipement, "systeme": systeme})
    assert r.status_code == 422
    assert client.get(f"{API}/incidents", headers=user).json() == []


def test_systeme_inconnu_par_defaut(client, user):
    assert declarer(client, user, equipement="ordinateur").json()["systeme"] == "autre"


def test_choix_inconnu_sans_penalite(client, user):
    r = client.post(f"{API}/assistance/rechercher", headers=user,
                    json={"texte": TEXTE, "equipement": "autre", "systeme": "autre"}).json()
    assert r["suggestions"][0]["source"]["reference"] == "KB-016"
    assert all(s["details"]["ajustement_compatibilite"] == 0 for s in r["suggestions"])
