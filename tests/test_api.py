"""Scénarios de test de l'API (plan minimal de tests du sujet)."""

import pytest
from conftest import entete_compte, entete_invite

from app.ia import EncodeurTfidf, ErreurModele, MoteurIA
from app.securite import masquer_secrets

API = "/api/v1"
WIFI = "Impossible de me connecter au Wi-Fi du bureau"
INCONNU = "Quelle est la recette de la tarte aux pommes ?"


def declarer(client, h, description=WIFI, **kw):
    corps = {"equipement": "ordinateur", "systeme": "windows", "message_erreur": "", "description": description, **kw}
    r = client.post(f"{API}/incidents", json=corps, headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def chercher(client, h, incident_id):
    r = client.post(f"{API}/assistance/rechercher", json={"incident_id": incident_id}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def avis(client, h, incident_id, article_id, resolu, **kw):
    return client.post(f"{API}/assistance/feedback", headers=h,
                       json={"incident_id": incident_id, "article_id": article_id, "resolu": resolu, **kw})


def article(client, ref):
    return next(a for a in client.get(f"{API}/connaissances").json() if a["reference"] == ref)


# 1. Incidents représentatifs de plusieurs catégories
@pytest.mark.parametrize("texte,categorie,ref", [
    (WIFI, "reseau", "KB-001"),
    ("Bourrage papier dans l'imprimante", "impression", "KB-008"),
    ("Ma boîte mail est pleine, quota dépassé", "messagerie", "KB-012"),
    ("Écran bleu et Windows redémarre tout seul", "systeme", "KB-015"),
    ("La licence du logiciel Office a expiré", "logiciel", "KB-022"),
    ("Mon écran externe n'est pas détecté", "materiel", "KB-023"),
    ("Mon compte est verrouillé", "acces", "KB-027"),
])
def test_categorisation_et_recherche(client, user, texte, categorie, ref):
    inc = declarer(client, user, texte)
    assert inc["categorie"] == categorie
    assert inc["priorite"] in ("basse", "moyenne", "haute", "critique")
    res = chercher(client, user, inc["id"])
    assert not res["repli"]
    assert res["suggestions"][0]["source"]["reference"] == ref


def test_priorite_indicative(client, user):
    assert declarer(client, user, "Plus d'internet, tout le service est touché")["priorite"] == "critique"
    assert declarer(client, user, "Bourrage papier dans l'imprimante")["priorite"] == "basse"


# 2. Recherche avec et sans solution
def test_suggestion_cite_sa_source(client, user):
    r = client.post(f"{API}/assistance/rechercher", json={"texte": WIFI, "systeme": "windows"}, headers=user).json()
    assert r["confiance"] >= r["seuil_confiance"]
    for s in r["suggestions"]:
        assert s["etapes"] and s["source"]["reference"].startswith("KB-")
        assert client.get(s["source"]["url"]).json()["titre"] == s["source"]["titre"]
        assert "similarite_semantique" in s["details"]


def test_message_erreur_pris_en_compte(client, user):
    inc = declarer(client, user, "Ce message apparaît au démarrage", message_erreur="Écran bleu CRITICAL_PROCESS_DIED")
    assert chercher(client, user, inc["id"])["suggestions"][0]["source"]["reference"] == "KB-015"


def test_recherche_libre_sans_solution(client, user):
    r = client.post(f"{API}/assistance/rechercher", json={"texte": INCONNU}, headers=user).json()
    assert r["repli"] and r["suggestions"] == [] and r["ticket"] is None and r["conseils"]


def test_compatibilite_systeme(client, user):
    r = client.post(f"{API}/assistance/rechercher", headers=user,
                    json={"texte": "La mise à jour Windows échoue", "systeme": "macos"}).json()
    for s in r["suggestions"]:
        if s["source"]["reference"] == "KB-016":
            assert s["details"]["ajustement_compatibilite"] < 0


# 3. Parcours résolu et escaladé
def test_parcours_resolu(client, user, tech):
    inc = declarer(client, user)
    s = chercher(client, user, inc["id"])["suggestions"][0]
    r = avis(client, user, inc["id"], s["article_id"], True, note=5, etapes_suivies=2)
    assert r.status_code == 201 and r.json()["statut_incident"] == "resolu"
    assert client.get(f"{API}/tickets", headers=user).json() == []
    stats = client.get(f"{API}/statistiques", headers=tech).json()
    assert stats["taux_resolution_assistee"] == 1.0 and stats["note_moyenne"] == 5
    assert stats["incidents_frequents"][0]["reference"] == "KB-001"
    assert client.post(f"{API}/incidents/{inc['id']}/escalader", headers=user).status_code == 409


def test_escalade_apres_echec_des_suggestions(client, user, tech):
    inc = declarer(client, user)
    suggestions = chercher(client, user, inc["id"])["suggestions"]
    for s in suggestions:
        r = avis(client, user, inc["id"], s["article_id"], False, note=1, obsolete=True, commentaire="Menu introuvable").json()
    assert r["statut_incident"] == "escalade" and r["ticket"]["motif"] == "suggestions_inefficaces"
    tid = r["ticket"]["id"]
    detail = client.get(f"{API}/tickets/{tid}", headers=tech).json()
    assert len(detail["essais"]) == len(suggestions)
    t = client.patch(f"{API}/tickets/{tid}", json={"statut": "en_cours"}, headers=tech).json()
    assert t["assigne_a"] == "technicien"
    assert client.patch(f"{API}/tickets/{tid}", json={"statut": "resolu"}, headers=tech).status_code == 422
    client.patch(f"{API}/tickets/{tid}", json={"statut": "resolu", "resolution": "Borne redémarrée"}, headers=tech)
    suivi = client.get(f"{API}/tickets", headers=user).json()[0]
    assert suivi["statut"] == "resolu" and suivi["resolution"] == "Borne redémarrée"
    art = client.get(f"{API}/connaissances/{suggestions[0]['article_id']}", headers=tech).json()
    assert art["signalements"] == 1


def test_escalade_confiance_faible(client, user):
    inc = declarer(client, user, INCONNU)
    r = chercher(client, user, inc["id"])
    assert r["repli"] and r["ticket"]["motif"] == "confiance_faible"
    assert client.get(f"{API}/incidents/{inc['id']}", headers=user).json()["statut"] == "escalade"


def test_escalade_manuelle(client, user):
    inc = declarer(client, user)
    r = client.post(f"{API}/incidents/{inc['id']}/escalader", json={"commentaire": "Besoin d'aide"}, headers=user)
    assert r.status_code == 201 and r.json()["numero"].startswith("TCK-")
    assert client.post(f"{API}/incidents/{inc['id']}/escalader", headers=user).status_code == 409


def test_feedback_article_non_propose(client, user):
    inc = declarer(client, user)
    chercher(client, user, inc["id"])
    assert avis(client, user, inc["id"], article(client, "KB-008")["id"], True).status_code == 422


# 4. Article désactivé ou modifié
def test_article_desactive(client, user, admin):
    art = article(client, "KB-001")
    assert client.delete(f"{API}/connaissances/{art['id']}", headers=admin).json()["actif"] is False
    assert client.get(f"{API}/connaissances/{art['id']}").status_code == 404
    r = client.post(f"{API}/assistance/rechercher", json={"texte": WIFI}, headers=user).json()
    assert all(s["article_id"] != art["id"] for s in r["suggestions"])
    client.patch(f"{API}/connaissances/{art['id']}", json={"actif": True}, headers=admin)
    r = client.post(f"{API}/assistance/rechercher", json={"texte": WIFI}, headers=user).json()
    assert r["suggestions"][0]["article_id"] == art["id"]


def test_article_modifie(client, user, tech):
    art = article(client, "KB-001")
    r = client.patch(f"{API}/connaissances/{art['id']}", json={"etapes": ["Nouvelle étape de test."]}, headers=tech).json()
    assert r["version"] == 2
    s = client.post(f"{API}/assistance/rechercher", json={"texte": WIFI}, headers=user).json()["suggestions"][0]
    assert s["etapes"] == ["Nouvelle étape de test."] and s["source"]["version"] == 2


def test_nouvel_article_et_nouvelle_categorie(client, user, admin, tech):
    r = client.post(f"{API}/categories", headers=admin,
                    json={"code": "telephonie", "libelle": "Téléphonie", "description": "Téléphone fixe et standard"})
    assert r.status_code == 201
    r = client.post(f"{API}/connaissances", headers=tech, json={
        "titre": "Téléphone fixe sans tonalité", "categorie": "telephonie",
        "resume": "Le téléphone fixe du bureau n'a plus de tonalité et les appels sont impossibles.",
        "etapes": ["Vérifiez le branchement du téléphone."]})
    assert r.status_code == 201
    res = client.post(f"{API}/assistance/rechercher", headers=user,
                      json={"texte": "Mon téléphone fixe n'a plus de tonalité"}).json()
    assert res["suggestions"][0]["article_id"] == r.json()["id"] and res["categorie"] == "telephonie"


# 5. Droits
def test_droits_anonyme_et_utilisateur(client, user):
    assert client.post(f"{API}/incidents", json={"equipement": "ordinateur", "systeme": "windows", "description": WIFI}).status_code == 401
    assert client.get(f"{API}/tickets", headers={"Authorization": "Bearer faux.jeton"}).status_code == 401
    refs = {a["reference"] for a in client.get(f"{API}/connaissances", headers=user).json()}
    assert "KB-031" not in refs and "KB-032" not in refs
    assert client.get(f"{API}/connaissances?inclure_inactifs=true", headers=user).status_code == 403
    assert client.get(f"{API}/statistiques", headers=user).status_code == 403
    assert client.patch(f"{API}/connaissances/1", json={"titre": "Piratage"}, headers=user).status_code == 403


def test_isolation_entre_utilisateurs(client, user):
    inc = declarer(client, user, INCONNU)
    tid = chercher(client, user, inc["id"])["ticket"]["id"]
    autre = entete_invite(client)
    assert client.get(f"{API}/incidents/{inc['id']}", headers=autre).status_code == 404
    assert client.get(f"{API}/tickets/{tid}", headers=autre).status_code == 404
    assert client.get(f"{API}/tickets", headers=autre).json() == []


def test_droits_technicien(client, tech):
    refs = {a["reference"] for a in client.get(f"{API}/connaissances?inclure_inactifs=true", headers=tech).json()}
    assert {"KB-031", "KB-032"} <= refs
    assert client.delete(f"{API}/connaissances/1", headers=tech).status_code == 403
    assert client.patch(f"{API}/connaissances/1", json={"actif": False}, headers=tech).status_code == 403
    assert client.get(f"{API}/comptes", headers=tech).status_code == 403
    assert client.post(f"{API}/categories", json={"code": "xx", "libelle": "XX"}, headers=tech).status_code == 403


def test_gestion_des_comptes(client, admin):
    r = client.post(f"{API}/comptes", headers=admin, json={"identifiant": "sara", "nom": "Sara", "mot_de_passe": "provisoire-1"})
    assert r.status_code == 201 and "empreinte" not in r.json()
    h = entete_compte(client, "sara", "provisoire-1")
    client.patch(f"{API}/comptes/{r.json()['id']}", json={"actif": False}, headers=admin)
    assert client.get(f"{API}/auth/moi", headers=h).status_code == 401
    assert client.patch(f"{API}/comptes/1", json={"actif": False}, headers=admin).status_code == 409
    assert client.post(f"{API}/auth/connexion", json={"identifiant": "admin", "mot_de_passe": "faux"}).status_code == 401


# 6. Textes vides et erreurs du modèle
@pytest.mark.parametrize("texte", ["", "     ", "abc", "12345 !!!", "x" * 2001])
def test_textes_invalides(client, user, texte):
    r = client.post(f"{API}/incidents", headers=user, json={"equipement": "ordinateur", "systeme": "windows", "description": texte})
    assert r.status_code == 422 and r.json()["erreur"]["details"][0]["champ"] == "description"
    assert client.post(f"{API}/assistance/rechercher", json={"texte": texte}, headers=user).status_code == 422


def test_recherche_sans_parametre(client, user):
    assert client.post(f"{API}/assistance/rechercher", json={}, headers=user).status_code == 422


class MoteurEnPanne(MoteurIA):
    def analyser(self, *a, **k):
        raise ErreurModele("panne simulée")

    def regrouper(self, *a, **k):
        raise RuntimeError("panne simulée")


def test_erreur_modele(fabrique):
    client = fabrique(moteur=MoteurEnPanne(EncodeurTfidf()))
    h = entete_invite(client)
    inc = declarer(client, h)
    assert inc["erreur_modele"] and inc["categorie"] == "indeterminee"
    r = chercher(client, h, inc["id"])
    assert r["repli"] and r["erreur_modele"] and r["ticket"]["motif"] == "erreur_modele"
    assert "panne simulée" not in r["message"]
    assert client.get(f"{API}/statistiques/recurrences", headers=entete_compte(client, "technicien")).status_code == 503


def test_exception_interne_du_modele():
    class Casse(EncodeurTfidf):
        def ajuster(self, corpus):
            raise ValueError("boom")
    with pytest.raises(ErreurModele):
        MoteurIA(Casse()).analyser("test", [], [])


# Sécurité, traçabilité, extension
def test_masquage_des_secrets(client, user):
    inc = declarer(client, user, "Je n'arrive pas à me connecter, mot de passe : Azerty123")
    assert inc["secret_masque"] and "Azerty123" not in inc["description"]
    assert masquer_secrets("mon mot de passe est expiré") == ("mon mot de passe est expiré", False)


def test_limitation_de_debit(fabrique):
    client = fabrique(limite_active=True, limite_connexion_par_minute=2, limite_par_minute=5)
    codes = [client.post(f"{API}/auth/connexion", json={"identifiant": "x", "mot_de_passe": "y"}).status_code for _ in range(3)]
    assert codes == [401, 401, 429]
    client.get(f"{API}/sante"); client.get(f"{API}/sante")
    r = client.get(f"{API}/sante")
    assert r.status_code == 429 and "Retry-After" in r.headers


def test_tracabilite(client, admin):
    rid = client.get(f"{API}/auth/moi", headers=admin).headers["X-Request-ID"]
    trace = client.get(f"{API}/journal", params={"requete_id": rid}, headers=admin).json()
    assert trace[0]["chemin"] == f"{API}/auth/moi" and trace[0]["role"] == "administrateur"


def test_recurrences(fabrique):
    client = fabrique(donnees_demo=True)
    r = client.get(f"{API}/statistiques/recurrences", headers=entete_compte(client, "technicien")).json()
    assert r["groupes"] and all(g["occurrences"] >= 3 for g in r["groupes"])
    assert any("VPN" in g["probleme"] for g in r["groupes"])


def test_moteur_tfidf_de_secours():
    from scripts.evaluer import evaluer
    m = evaluer(MoteurIA(EncodeurTfidf()))
    assert m["classification_exactitude"] > 0.7 and m["recherche_hit_at_3"] > 0.6


def test_qualite_minimale(encodeur):
    from scripts.evaluer import evaluer
    m = evaluer(MoteurIA(encodeur))
    assert m["classification_exactitude"] >= 0.8 and m["recherche_hit_at_1"] >= 0.7
