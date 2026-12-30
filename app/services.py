"""Logique métier : incidents, assistance, escalade, statistiques."""

import logging
from collections import Counter
from datetime import datetime, timedelta, timezone

from .db import maintenant
from .ia import CATEGORIE_INCONNUE, estimer_priorite
from .securite import masquer_secrets

logger = logging.getLogger("assistant")

MOTIFS = {
    "confiance_faible": "Aucune procédure suffisamment pertinente",
    "suggestions_inefficaces": "Les procédures proposées n'ont pas résolu le problème",
    "demande_utilisateur": "Demande de l'utilisateur",
    "erreur_modele": "Assistant automatique indisponible",
}

CONSEILS_REPLI = [
    "Notez le message d'erreur exact et l'heure d'apparition du problème.",
    "Enregistrez votre travail en cours si c'est possible.",
    "Ne communiquez jamais votre mot de passe, même à un technicien.",
]


class ErreurMetier(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code, self.message = code, message


def est_support(acteur):
    return acteur["role"] in ("technicien", "administrateur")


def texte_incident(inc):
    return f"{inc['description']}. {inc['message_erreur']}" if inc["message_erreur"] else inc["description"]


def numero_ticket(i):
    return f"TCK-{i:05d}"


def source(a):
    return {"article_id": a["id"], "reference": a["reference"], "titre": a["titre"],
            "version": a["version"], "modifie_le": a["modifie_le"], "url": f"/api/v1/connaissances/{a['id']}"}


class Service:
    def __init__(self, base, moteur):
        self.base, self.moteur = base, moteur

    # --- Analyse -------------------------------------------------------------
    def _contexte(self, c):
        cats = c.tous("SELECT code, libelle, description, priorite_defaut FROM categories WHERE actif = 1 ORDER BY code")
        arts = c.tous("""SELECT a.id, a.reference, a.titre, a.categorie, a.resume, a.mots_cles, a.etapes,
                         a.equipements, a.systemes, a.version, a.modifie_le
                         FROM articles a JOIN categories k ON k.code = a.categorie
                         WHERE a.actif = 1 AND k.actif = 1 AND a.visibilite = 'public' ORDER BY a.id""")
        return arts, cats

    def analyser(self, c, texte, equipement=None, systeme=None):
        arts, cats = self._contexte(c)
        try:
            r = self.moteur.analyser(texte, arts, cats, equipement, systeme)
            r["erreur_modele"] = False
        except Exception as exc:  # toute panne du modèle bascule vers le support humain
            logger.error("Erreur du modèle : %s", exc)
            prio, raison = estimer_priorite(texte)
            r = {"categorie": CATEGORIE_INCONNUE, "confiance_categorie": 0.0, "alternatives": [],
                 "priorite": prio, "raison_priorite": raison, "confiance": 0.0, "suggestions": [],
                 "latence_ms": 0.0, "erreur_modele": True}
        libelles = {k["code"]: k["libelle"] for k in cats}
        r["categorie_libelle"] = libelles.get(r["categorie"], "Non déterminée")
        for alt in r["alternatives"]:
            alt["libelle"] = libelles.get(alt["categorie"], alt["categorie"])
        return r

    # --- Incidents -----------------------------------------------------------
    def _libelle(self, c, code):
        k = c.un("SELECT libelle FROM categories WHERE code = ?", code)
        return k["libelle"] if k else "Non déterminée"

    def _incident(self, c, incident_id, acteur):
        inc = c.un("SELECT * FROM incidents WHERE id = ?", incident_id)
        if not inc or (inc["proprietaire"] != acteur["id"] and not est_support(acteur)):
            raise ErreurMetier(404, "Incident introuvable.")
        return inc

    def _vue_incident(self, c, inc):
        vue = {k: v for k, v in inc.items() if k != "proprietaire"}
        vue["categorie_libelle"] = self._libelle(c, inc["categorie"])
        t = c.un("SELECT id FROM tickets WHERE incident_id = ?", inc["id"])
        vue["ticket"] = self._vue_ticket(c, t["id"]) if t else None
        return vue

    def creer_incident(self, donnees, acteur):
        desc, m1 = masquer_secrets(donnees["description"])
        err, m2 = masquer_secrets(donnees["message_erreur"])
        with self.base.connexion() as c:
            r = self.analyser(c, texte_incident({"description": desc, "message_erreur": err}),
                              donnees["equipement"], donnees["systeme"])
            i = c.inserer("incidents", proprietaire=acteur["id"], equipement=donnees["equipement"],
                          systeme=donnees["systeme"], message_erreur=err, description=desc,
                          categorie=r["categorie"], confiance_categorie=r["confiance_categorie"],
                          priorite=r["priorite"], raison_priorite=r["raison_priorite"],
                          erreur_modele=r["erreur_modele"], cree_le=maintenant())
            vue = self._vue_incident(c, c.un("SELECT * FROM incidents WHERE id = ?", i))
        vue["secret_masque"] = m1 or m2
        vue["alternatives"] = r["alternatives"]
        return vue

    def lister_incidents(self, acteur, limite=50):
        with self.base.connexion() as c:
            if est_support(acteur):
                lignes = c.tous("SELECT * FROM incidents ORDER BY id DESC LIMIT ?", limite)
            else:
                lignes = c.tous("SELECT * FROM incidents WHERE proprietaire = ? ORDER BY id DESC LIMIT ?", acteur["id"], limite)
            return [self._vue_incident(c, l) for l in lignes]

    def lire_incident(self, incident_id, acteur):
        with self.base.connexion() as c:
            return self._vue_incident(c, self._incident(c, incident_id, acteur))

    # --- Recherche -----------------------------------------------------------
    def rechercher(self, demande, acteur):
        with self.base.connexion() as c:
            inc = None
            if demande.get("incident_id"):
                inc = self._incident(c, demande["incident_id"], acteur)
                if inc["statut"] not in ("nouveau", "en_assistance"):
                    raise ErreurMetier(409, "Cet incident est déjà clôturé ou escaladé.")
                r = self.analyser(c, texte_incident(inc), inc["equipement"], inc["systeme"])
            else:
                r = self.analyser(c, masquer_secrets(demande["texte"])[0], demande.get("equipement"), demande.get("systeme"))

            deja = set()
            if inc:
                deja = {f["article_id"] for f in c.tous("SELECT article_id FROM feedbacks WHERE incident_id = ?", inc["id"])}
            suggestions = []
            for s in r["suggestions"]:
                a = s["article"]
                if a["id"] in deja:
                    continue
                suggestions.append({"rang": len(suggestions) + 1, "article_id": a["id"], "titre": a["titre"],
                                    "resume": a["resume"], "categorie": a["categorie"], "etapes": a["etapes"],
                                    "score": s["score"], "details": s["details"], "source": source(a)})
            reponse = {
                "incident_id": inc["id"] if inc else None,
                "categorie": r["categorie"], "categorie_libelle": r["categorie_libelle"],
                "confiance_categorie": r["confiance_categorie"], "priorite": r["priorite"],
                "confiance": r["confiance"], "seuil_confiance": self.moteur.seuil_confiance,
                "repli": not suggestions, "erreur_modele": r["erreur_modele"],
                "suggestions": suggestions, "ticket": None, "latence_ms": r["latence_ms"],
                "modele": self.moteur.description["modele"],
            }
            if suggestions:
                reponse["message"] = f"{len(suggestions)} procédure(s) pertinente(s) trouvée(s) dans la base de connaissances."
                if inc:
                    c.modifier("incidents", "id", inc["id"], statut="en_assistance", confiance=r["confiance"],
                               categorie=r["categorie"], confiance_categorie=r["confiance_categorie"],
                               priorite=r["priorite"], raison_priorite=r["raison_priorite"], erreur_modele=False,
                               suggestions=[{"article_id": s["article_id"], "reference": s["source"]["reference"],
                                             "score": s["score"]} for s in suggestions])
                return reponse

            if r["erreur_modele"]:
                motif, msg = "erreur_modele", "L'assistant automatique est momentanément indisponible."
            elif deja:
                motif, msg = "suggestions_inefficaces", "Toutes les procédures proposées ont été essayées."
            else:
                motif, msg = "confiance_faible", "Je n'ai trouvé aucune procédure suffisamment fiable pour ce problème."
            reponse["motif_repli"] = motif
            reponse["conseils"] = CONSEILS_REPLI
            if inc:
                c.modifier("incidents", "id", inc["id"], confiance=r["confiance"], erreur_modele=r["erreur_modele"])
                reponse["ticket"] = self._creer_ticket(c, inc, motif, "")
                msg += f" Votre demande a été transmise au support (ticket {reponse['ticket']['numero']})."
            else:
                msg += " Déclarez un incident pour être mis en relation avec un technicien."
            reponse["message"] = msg
            return reponse

    # --- Feedback et escalade ------------------------------------------------
    def feedback(self, f, acteur):
        with self.base.connexion() as c:
            inc = self._incident(c, f["incident_id"], acteur)
            if inc["statut"] != "en_assistance":
                raise ErreurMetier(409, "Cet incident n'est pas en cours d'assistance.")
            proposes = [s["article_id"] for s in inc["suggestions"]]
            if f["article_id"] not in proposes:
                raise ErreurMetier(422, "Cet article ne fait pas partie des suggestions de l'incident.")
            if c.un("SELECT id FROM feedbacks WHERE incident_id = ? AND article_id = ?", inc["id"], f["article_id"]):
                raise ErreurMetier(409, "Cette suggestion a déjà été évaluée.")
            commentaire, masque = masquer_secrets(f["commentaire"])
            fid = c.inserer("feedbacks", **{**f, "commentaire": commentaire}, cree_le=maintenant())
            ticket, restantes = None, []
            if f["resolu"]:
                statut = "resolu"
                c.modifier("incidents", "id", inc["id"], statut=statut)
            else:
                vus = {x["article_id"] for x in c.tous("SELECT article_id FROM feedbacks WHERE incident_id = ?", inc["id"])}
                restantes = [a for a in proposes if a not in vus]
                statut = "en_assistance"
                if not restantes:
                    ticket = self._creer_ticket(c, inc, "suggestions_inefficaces", commentaire)
                    statut = "escalade"
            return {"id": fid, "incident_id": inc["id"], "statut_incident": statut,
                    "suggestions_restantes": restantes, "ticket": ticket, "secret_masque": masque}

    def _creer_ticket(self, c, inc, motif, commentaire):
        t = maintenant()
        tid = c.inserer("tickets", incident_id=inc["id"], motif=motif, commentaire=commentaire,
                        priorite=inc["priorite"], cree_le=t, modifie_le=t)
        c.modifier("incidents", "id", inc["id"], statut="escalade")
        return self._vue_ticket(c, tid)

    def escalader(self, incident_id, commentaire, acteur):
        with self.base.connexion() as c:
            inc = self._incident(c, incident_id, acteur)
            if inc["statut"] == "escalade":
                raise ErreurMetier(409, "Un ticket existe déjà pour cet incident.")
            if inc["statut"] == "resolu":
                raise ErreurMetier(409, "Cet incident est déjà résolu.")
            essaye = c.valeur("SELECT COUNT(*) FROM feedbacks WHERE incident_id = ?", inc["id"])
            motif = "erreur_modele" if inc["erreur_modele"] else ("suggestions_inefficaces" if essaye else "demande_utilisateur")
            return self._creer_ticket(c, inc, motif, masquer_secrets(commentaire)[0])

    # --- Tickets -------------------------------------------------------------
    _SQL_TICKET = """SELECT t.*, i.description, i.message_erreur, i.equipement, i.systeme, i.categorie,
                     i.confiance, i.suggestions, i.proprietaire, COALESCE(k.libelle, 'Non déterminée') AS categorie_libelle
                     FROM tickets t JOIN incidents i ON i.id = t.incident_id
                     LEFT JOIN categories k ON k.code = i.categorie"""

    @staticmethod
    def _habiller(t):
        t.pop("proprietaire", None)
        t["numero"] = numero_ticket(t["id"])
        t["motif_libelle"] = MOTIFS.get(t["motif"], t["motif"])
        return t

    def _vue_ticket(self, c, tid):
        return self._habiller(c.un(self._SQL_TICKET + " WHERE t.id = ?", tid))

    def lister_tickets(self, acteur, statut=None):
        sql, params, conds = self._SQL_TICKET, [], []
        if not est_support(acteur):
            conds.append("i.proprietaire = ?"); params.append(acteur["id"])
        if statut:
            conds.append("t.statut = ?"); params.append(statut)
        if conds:
            sql += " WHERE " + " AND ".join(conds)
        sql += """ ORDER BY CASE t.statut WHEN 'resolu' THEN 1 ELSE 0 END,
                   CASE t.priorite WHEN 'critique' THEN 0 WHEN 'haute' THEN 1 WHEN 'moyenne' THEN 2 ELSE 3 END,
                   t.id DESC LIMIT 200"""
        with self.base.connexion() as c:
            return [self._habiller(t) for t in c.tous(sql, *params)]

    def lire_ticket(self, tid, acteur):
        with self.base.connexion() as c:
            t = c.un(self._SQL_TICKET + " WHERE t.id = ?", tid)
            if not t or (t["proprietaire"] != acteur["id"] and not est_support(acteur)):
                raise ErreurMetier(404, "Ticket introuvable.")
            t = self._habiller(t)
            t["essais"] = c.tous("""SELECT a.reference, a.titre, f.resolu, f.note, f.obsolete, f.commentaire, f.etapes_suivies
                                    FROM feedbacks f JOIN articles a ON a.id = f.article_id WHERE f.incident_id = ?""", t["incident_id"])
            return t

    def modifier_ticket(self, tid, maj, acteur):
        with self.base.connexion() as c:
            t = c.un("SELECT * FROM tickets WHERE id = ?", tid)
            if not t:
                raise ErreurMetier(404, "Ticket introuvable.")
            statut = maj.get("statut", t["statut"])
            if "resolution" in maj:
                maj["resolution"] = masquer_secrets(maj["resolution"])[0]
            if statut == "resolu" and not maj.get("resolution", t["resolution"]):
                raise ErreurMetier(422, "Une résolution est requise pour clôturer le ticket.")
            if statut == "ouvert" and "statut" in maj:
                maj["assigne_a"] = None
            elif statut != "ouvert" and not t["assigne_a"]:
                maj["assigne_a"] = acteur["identifiant"]
            c.modifier("tickets", "id", tid, **maj, modifie_le=maintenant())
            return self._vue_ticket(c, tid)

    # --- Statistiques --------------------------------------------------------
    def statistiques(self):
        with self.base.connexion() as c:
            par_statut = {r["statut"]: r["n"] for r in c.tous("SELECT statut, COUNT(*) n FROM incidents GROUP BY statut")}
            resolus, escalades = par_statut.get("resolu", 0), par_statut.get("escalade", 0)
            termines = resolus + escalades
            cats = c.tous("""SELECT i.categorie, COALESCE(k.libelle, 'Non déterminée') libelle, COUNT(*) total,
                             SUM(i.statut = 'resolu') resolus, SUM(i.statut = 'escalade') escalades
                             FROM incidents i LEFT JOIN categories k ON k.code = i.categorie
                             GROUP BY i.categorie ORDER BY total DESC""")
            for k in cats:
                fin = k["resolus"] + k["escalades"]
                k["taux_resolution"] = round(k["resolus"] / fin, 3) if fin else None
            freq = Counter()
            for i in c.tous("SELECT suggestions FROM incidents"):
                if i["suggestions"]:
                    freq[i["suggestions"][0]["article_id"]] += 1
            arts = {a["id"]: a for a in c.tous("""SELECT a.id, a.reference, a.titre, ROUND(AVG(f.note), 2) note_moyenne,
                    COUNT(f.id) essais, COALESCE(SUM(f.resolu), 0) resolutions FROM articles a
                    LEFT JOIN feedbacks f ON f.article_id = a.id GROUP BY a.id""")}
            frequents = [{**arts[i], "occurrences": n} for i, n in freq.most_common(8) if i in arts]
            depuis = (datetime.now(timezone.utc) - timedelta(days=13)).date().isoformat()
            jours = {r["jour"]: r for r in c.tous("""SELECT substr(cree_le, 1, 10) jour, COUNT(*) total,
                     SUM(statut = 'resolu') resolus FROM incidents WHERE cree_le >= ? GROUP BY jour""", depuis)}
            evolution = []
            for d in range(14):
                j = (datetime.now(timezone.utc) - timedelta(days=13 - d)).date().isoformat()
                evolution.append(jours.get(j, {"jour": j, "total": 0, "resolus": 0}))
            note = c.valeur("SELECT AVG(note) FROM feedbacks")
            return {
                "total_incidents": sum(par_statut.values()),
                "resolus_par_assistant": resolus,
                "escalades": escalades,
                "en_cours": par_statut.get("nouveau", 0) + par_statut.get("en_assistance", 0),
                "taux_resolution_assistee": round(resolus / termines, 3) if termines else None,
                "note_moyenne": round(note, 2) if note else None,
                "signalements_obsoletes": c.valeur("SELECT COUNT(*) FROM feedbacks WHERE obsolete = 1 AND traite = 0"),
                "erreurs_modele": c.valeur("SELECT COUNT(*) FROM incidents WHERE erreur_modele = 1"),
                "par_categorie": cats,
                "incidents_frequents": frequents,
                "par_priorite": {r["priorite"]: r["n"] for r in c.tous("SELECT priorite, COUNT(*) n FROM incidents GROUP BY priorite")},
                "tickets_par_statut": {r["statut"]: r["n"] for r in c.tous("SELECT statut, COUNT(*) n FROM tickets GROUP BY statut")},
                "tickets_par_motif": [{"motif": MOTIFS.get(r["motif"], r["motif"]), "total": r["n"]} for r in
                                      c.tous("SELECT motif, COUNT(*) n FROM tickets GROUP BY motif ORDER BY n DESC")],
                "evolution": evolution,
            }

    def recurrences(self, jours=30, minimum=3):
        now = datetime.now(timezone.utc)
        depuis = (now - timedelta(days=jours)).isoformat(timespec="seconds")
        with self.base.connexion() as c:
            tickets = c.tous(self._SQL_TICKET + " WHERE t.cree_le >= ? ORDER BY t.id DESC LIMIT 500", depuis)
            try:
                groupes = self.moteur.regrouper([texte_incident(t) for t in tickets], minimum)
            except Exception as exc:
                logger.error("Erreur du modèle : %s", exc)
                raise ErreurMetier(503, "Le modèle d'analyse est indisponible.") from exc
            milieu = (now - timedelta(days=jours / 2)).isoformat(timespec="seconds")
            sortie = []
            for g in groupes:
                membres = [tickets[i] for i in g["membres"]]
                centre = tickets[g["centre"]]
                recents = sum(m["cree_le"] >= milieu for m in membres)
                refs = Counter(m["suggestions"][0]["article_id"] for m in membres if m["suggestions"])
                art = c.un("SELECT id, reference, titre FROM articles WHERE id = ?", refs.most_common(1)[0][0]) if refs else None
                if art:
                    reco = f"Rechercher la cause racine et revoir la procédure {art['reference']}, qui ne suffit pas."
                else:
                    reco = "Aucune procédure ne couvre ce problème : envisagez de créer un article."
                sortie.append({
                    "probleme": centre["description"], "categorie": centre["categorie_libelle"],
                    "occurrences": len(membres), "ouverts": sum(m["statut"] != "resolu" for m in membres),
                    "cohesion": g["cohesion"],
                    "tendance": "hausse" if recents > len(membres) / 2 else ("baisse" if recents < len(membres) / 2 else "stable"),
                    "premiere": min(m["cree_le"] for m in membres), "derniere": max(m["cree_le"] for m in membres),
                    "exemples": list(dict.fromkeys(m["description"] for m in membres))[:4],
                    "tickets": [numero_ticket(m["id"]) for m in membres],
                    "article_lie": art, "recommandation": reco,
                })
            return {"periode_jours": jours, "minimum": minimum, "tickets_analyses": len(tickets), "groupes": sortie}
