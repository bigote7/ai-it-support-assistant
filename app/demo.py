"""Chargement de la base de connaissances et d'un historique fictif."""

import json
import random
from datetime import datetime, timedelta, timezone

from .config import DOSSIER_DONNEES
from .db import maintenant

# (référence, nombre d'incidents, part résolue par l'assistant, formulations)
HISTORIQUE = [
    ("KB-003", 9, 0.3, ["Le VPN ne se connecte pas depuis mon domicile", "Connexion VPN impossible en télétravail",
                        "Le VPN échoue quand je travaille à distance", "Impossible d'établir la connexion VPN à la maison"]),
    ("KB-008", 7, 0.5, ["Bourrage papier dans l'imprimante du 2e étage", "Encore un bourrage papier sur l'imprimante",
                        "Feuille coincée dans l'imprimante, bourrage papier"]),
    ("KB-001", 8, 0.9, ["Je n'arrive pas à me connecter au Wi-Fi", "Le Wi-Fi est introuvable sur mon portable"]),
    ("KB-012", 6, 0.8, ["Ma boîte mail est pleine", "Quota de ma boîte mail dépassé"]),
    ("KB-014", 6, 0.6, ["Mon ordinateur est très lent", "Le PC rame énormément"]),
    ("KB-021", 5, 0.8, ["Mon micro ne marche pas dans Teams", "On ne m'entend pas en réunion Teams"]),
    ("KB-027", 5, 0.6, ["Mon compte est verrouillé", "Compte bloqué après plusieurs essais"]),
    ("KB-023", 4, 0.75, ["Mon écran externe n'est pas détecté", "Le deuxième écran affiche aucun signal"]),
    ("KB-010", 4, 0.75, ["Impossible d'envoyer des e-mails", "Mes mails restent dans la boîte d'envoi"]),
    ("KB-016", 4, 0.25, ["La mise à jour Windows échoue", "Échec de l'installation de la mise à jour Windows"]),
    ("KB-022", 3, 0.0, ["Office indique que ma licence a expiré", "Licence expirée sur Office"]),
    ("KB-025", 2, 1.0, ["Je n'ai plus de son sur l'ordinateur"]),
    ("KB-019", 3, 0.7, ["L'application plante au démarrage"]),
]


def initialiser_connaissances(c):
    if c.valeur("SELECT COUNT(*) FROM categories"):
        return
    for cat in json.loads((DOSSIER_DONNEES / "categories.json").read_text("utf-8")):
        c.inserer("categories", **cat)
    t = maintenant()
    for a in json.loads((DOSSIER_DONNEES / "connaissances.json").read_text("utf-8")):
        c.inserer("articles", **a, cree_le=t, modifie_le=t)


def generer_historique(c, technicien="technicien"):
    if c.valeur("SELECT COUNT(*) FROM incidents"):
        return
    alea = random.Random(12)
    fin = datetime.now(timezone.utc)
    cats = {x["code"]: x for x in c.tous("SELECT * FROM categories")}
    evenements = []
    for ref, n, part, textes in HISTORIQUE:
        art = c.un("SELECT * FROM articles WHERE reference = ?", ref)
        if not art:
            continue
        for i in range(n):
            quand = fin - timedelta(days=alea.uniform(0.2, 28))
            evenements.append((quand, art, textes[i % len(textes)], i < round(n * part)))
    for quand, art, texte, resolu in sorted(evenements, key=lambda e: e[0]):
        t = quand.isoformat(timespec="seconds")
        prio = cats[art["categorie"]]["priorite_defaut"]
        conf = round(alea.uniform(0.55, 0.98), 3)
        inc = c.inserer(
            "incidents", proprietaire=f"demo-{alea.randint(1, 20)}",
            equipement="imprimante" if art["categorie"] == "impression" else "ordinateur",
            systeme="windows", description=texte, categorie=art["categorie"],
            confiance_categorie=round(alea.uniform(0.6, 0.97), 3), priorite=prio,
            raison_priorite="priorité par défaut de la catégorie",
            statut="resolu" if resolu else "escalade", confiance=conf,
            suggestions=[{"article_id": art["id"], "reference": art["reference"], "score": conf}], cree_le=t,
        )
        c.inserer("feedbacks", incident_id=inc, article_id=art["id"], resolu=resolu,
                  note=alea.choice([4, 5, 5]) if resolu else alea.choice([1, 2, 3]),
                  obsolete=(not resolu and art["reference"] == "KB-022" and alea.random() < 0.8),
                  commentaire="" if resolu or art["reference"] != "KB-022" else "Le menu décrit n'existe plus.",
                  etapes_suivies=len(art["etapes"]), cree_le=t)
        if not resolu:
            ancien = (fin - quand).days > 6
            statut = "resolu" if ancien else alea.choice(["ouvert", "ouvert", "en_cours"])
            c.inserer("tickets", incident_id=inc, motif="suggestions_inefficaces", priorite=prio, statut=statut,
                      assigne_a=None if statut == "ouvert" else technicien,
                      resolution="Problème corrigé par le support." if statut == "resolu" else "",
                      cree_le=t, modifie_le=t)
