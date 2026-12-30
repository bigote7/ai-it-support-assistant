"""Composant intelligent : classification des incidents et recherche sémantique.

Deux encodeurs interchangeables :
- EncodeurTransformer : plongements de phrases multilingues (sentence-transformers).
- EncodeurTfidf : repli lexical TF-IDF (mots + n-grammes de caractères).
"""

import hashlib
import json
import logging
import os
import re
import threading
import time
import unicodedata

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion

from .config import DOSSIER_DONNEES

logger = logging.getLogger("assistant.ia")

CATEGORIE_INCONNUE = "indeterminee"
PRIORITES = ["basse", "moyenne", "haute", "critique"]


class ErreurModele(Exception):
    """Le modèle d'IA est indisponible ou a échoué."""


def normaliser(texte: str) -> str:
    texte = unicodedata.normalize("NFKD", texte.lower())
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texte.replace("’", "'")).strip()


def _normaliser_lignes(m):
    normes = np.linalg.norm(m, axis=1, keepdims=True)
    return m / np.maximum(normes, 1e-9)


def _vectoriseur():
    return FeatureUnion([
        ("mots", TfidfVectorizer(preprocessor=normaliser, ngram_range=(1, 2), sublinear_tf=True)),
        ("car", TfidfVectorizer(preprocessor=normaliser, analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)),
    ])


class EncodeurTransformer:
    nom = "transformer"
    # Paramètres de combinaison propres à l'échelle des scores de l'encodeur.
    poids_lexical = 0.25
    poids_categorie = 0.12
    echelle = (0.20, 0.80)  # score brut -> confiance 0..1
    seuil_recurrence = 0.62

    def __init__(self, modele):
        # Empêche transformers de charger une installation TensorFlow incompatible.
        os.environ.setdefault("USE_TF", "0")
        os.environ.setdefault("USE_FLAX", "0")
        os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
        from sentence_transformers import SentenceTransformer

        self.modele_id = modele
        try:
            self._modele = SentenceTransformer(modele, device="cpu", local_files_only=True)
        except Exception:
            self._modele = SentenceTransformer(modele, device="cpu")
        self._cache = {}
        self._verrou = threading.Lock()

    def ajuster(self, corpus):
        return self

    def encoder(self, textes):
        with self._verrou:
            manquants = [t for t in dict.fromkeys(textes) if t not in self._cache]
            if manquants:
                vecteurs = self._modele.encode(
                    manquants, normalize_embeddings=True, batch_size=32, show_progress_bar=False
                )
                if len(self._cache) > 5000:
                    self._cache.clear()
                    return self._modele.encode(list(textes), normalize_embeddings=True, show_progress_bar=False)
                self._cache.update(zip(manquants, vecteurs))
            return np.vstack([self._cache[t] for t in textes])


class EncodeurTfidf:
    nom = "tfidf"
    modele_id = "tfidf-mots-caracteres"
    poids_lexical = 0.0
    poids_categorie = 0.08
    echelle = (0.07, 0.47)
    seuil_recurrence = 0.35

    def __init__(self):
        self._vec = _vectoriseur()

    def ajuster(self, corpus):
        nouveau = EncodeurTfidf()
        nouveau._vec.fit(corpus)
        return nouveau

    def encoder(self, textes):
        return _normaliser_lignes(self._vec.transform(textes).toarray())


def creer_encodeur(moteur, modele):
    if moteur == "tfidf":
        return EncodeurTfidf()
    try:
        return EncodeurTransformer(modele)
    except Exception as exc:
        if moteur == "transformer":
            raise ErreurModele(f"Chargement du modèle impossible : {exc}") from exc
        logger.warning("Modèle %s indisponible (%s) : repli sur TF-IDF.", modele, exc)
        return EncodeurTfidf()


# --- Priorité indicative (règles explicables) ---------------------------------

_REGLES_PRIORITE = [
    ("critique", "suspicion d'incident de sécurité",
     r"rancon|ransom|chiffres?\b.*(fichier|donnee)|(fichier|donnee)s?.*chiffr|pirat|fuite de donnees|j'ai clique|intrusion"),
    ("critique", "plusieurs utilisateurs touchés",
     r"tout le (service|monde|bureau|batiment|site)|toute (l'equipe|l'entreprise|la societe)|tous (les|mes) (collegues|utilisateurs|postes|ordinateurs)|personne ne (peut|n'a)|production (est )?(arretee|bloquee|en panne)"),
    ("haute", "activité bloquée ou urgence signalée",
     r"urgent|bloquant|je ne peux (plus|pas) travailler|impossible de travailler|ne (s'allume|demarre) plus|ecran bleu|virus|malware|menace|phishing|hameconnage|client attend"),
    ("basse", "gêne mineure",
     r"pas urgent|sans urgence|quand vous aurez le temps|mineur|legerement|de temps en temps|parfois"),
]


def estimer_priorite(texte: str, priorite_defaut: str = "moyenne"):
    t = normaliser(texte)
    niveau = PRIORITES.index(priorite_defaut) if priorite_defaut in PRIORITES else 1
    for cible, raison, motif in _REGLES_PRIORITE:
        if re.search(motif, t):
            i = PRIORITES.index(cible)
            if cible == "basse" or i > niveau:
                return cible, raison
            return PRIORITES[niveau], raison
    return PRIORITES[niveau], "priorité par défaut de la catégorie"


# --- Moteur --------------------------------------------------------------------

def texte_article(a):
    return f"{a['titre']}. {a['resume']}"


class MoteurIA:
    def __init__(self, encodeur, seuil_confiance=0.45, nb_suggestions=3, exemples=None):
        self.encodeur_base = encodeur
        self.seuil_confiance = seuil_confiance
        self.nb_suggestions = nb_suggestions
        if exemples is None:
            exemples = json.loads((DOSSIER_DONNEES / "entrainement.json").read_text("utf-8"))
        self.exemples = exemples
        self._index = None
        self._verrou = threading.Lock()

    @property
    def description(self):
        return {"moteur": self.encodeur_base.nom, "modele": self.encodeur_base.modele_id,
                "seuil_confiance": self.seuil_confiance}

    # Construction de l'index, reconstruite dès que la base change.
    def _obtenir_index(self, articles, categories):
        cle = hashlib.sha256(json.dumps([articles, categories], sort_keys=True, default=str).encode()).hexdigest()
        with self._verrou:
            if self._index and self._index["cle"] == cle:
                return self._index
            cats = {c["code"]: c for c in categories}
            textes, etiquettes = [], []
            for code, liste in self.exemples.items():
                if code in cats:
                    textes += liste
                    etiquettes += [code] * len(liste)
            for a in articles:
                if a["categorie"] in cats:
                    textes += [a["titre"], a["resume"]]
                    etiquettes += [a["categorie"]] * 2
            for code, c in cats.items():
                if code not in self.exemples:  # catégorie créée par l'administrateur
                    textes += [c["libelle"], f"{c['libelle']}. {c.get('description', '')}"]
                    etiquettes += [code, code]

            docs = [texte_article(a) for a in articles]
            lexicaux = [f"{a['titre']} {a['titre']} {a['resume']} {a.get('mots_cles', '')}" for a in articles]
            corpus = textes + docs + lexicaux or ["vide"]
            enc = self.encodeur_base.ajuster(corpus)

            clf = None
            if len(set(etiquettes)) >= 2:
                clf = LogisticRegression(C=10.0, max_iter=2000, class_weight="balanced")
                clf.fit(enc.encoder(textes), etiquettes)

            index = {"cle": cle, "enc": enc, "clf": clf, "cats": cats, "articles": articles}
            if articles:
                index["docs"] = enc.encoder(docs)
                index["titres"] = enc.encoder([a["titre"] for a in articles])
                vec = _vectoriseur().fit(lexicaux + textes)
                index["vec"] = vec
                index["lex"] = _normaliser_lignes(vec.transform(lexicaux).toarray())
            self._index = index
            return index

    def _classer(self, index, q):
        clf = index["clf"]
        if clf is None:
            seule = next(iter(index["cats"]), CATEGORIE_INCONNUE)
            return {seule: 0.5 if index["cats"] else 0.0}
        probas = clf.predict_proba(q)[0]
        return dict(sorted(zip(clf.classes_.tolist(), probas.tolist()), key=lambda x: -x[1]))

    def _confiance(self, brut):
        bas, haut = self.encodeur_base.echelle
        return float(min(1.0, max(0.0, (brut - bas) / (haut - bas))))

    def _scorer(self, index, texte, q, probas, equipement, systeme):
        enc = index["enc"]
        sem = np.maximum(index["docs"] @ q[0], index["titres"] @ q[0])
        lex = index["lex"] @ _normaliser_lignes(index["vec"].transform([texte]).toarray())[0]
        resultats = []
        for i, a in enumerate(index["articles"]):
            p_cat = probas.get(a["categorie"], 0.0)
            brut = (1 - enc.poids_lexical) * sem[i] + enc.poids_lexical * lex[i] + enc.poids_categorie * p_cat
            compat = 0.0
            if systeme and systeme != "autre" and a.get("systemes") and systeme not in a["systemes"]:
                compat -= 0.25
            if equipement and equipement != "autre" and a.get("equipements") and equipement not in a["equipements"]:
                compat -= 0.10
            resultats.append({
                "article": a,
                "score": self._confiance(brut + compat),
                "details": {
                    "similarite_semantique": round(float(sem[i]), 3),
                    "similarite_lexicale": round(float(lex[i]), 3),
                    "probabilite_categorie": round(p_cat, 3),
                    "ajustement_compatibilite": round(compat, 2),
                },
            })
        resultats.sort(key=lambda r: -r["score"])
        return resultats

    def analyser(self, texte, articles, categories, equipement=None, systeme=None):
        """Classe l'incident et recherche les procédures pertinentes."""
        debut = time.perf_counter()
        try:
            index = self._obtenir_index(articles, categories)
            q = index["enc"].encoder([texte])
            probas = self._classer(index, q)
            classes = self._scorer(index, texte, q, probas, equipement, systeme) if articles else []
        except ErreurModele:
            raise
        except Exception as exc:
            raise ErreurModele(str(exc)) from exc

        categorie, p_cat = next(iter(probas.items()))
        confiance = classes[0]["score"] if classes else 0.0
        suggestions = []
        if confiance >= self.seuil_confiance:
            plancher = max(self.seuil_confiance * 0.8, confiance - 0.35)
            suggestions = [r for r in classes[: self.nb_suggestions] if r["score"] >= plancher]
            # La recherche corrige une classification hésitante.
            cat_top = suggestions[0]["article"]["categorie"]
            if cat_top != categorie and cat_top in index["cats"] and p_cat < 0.6:
                categorie = cat_top
                p_cat = max(probas.get(cat_top, 0.0), confiance)
        elif p_cat < 0.5:
            categorie = CATEGORIE_INCONNUE

        defaut = index["cats"].get(categorie, {}).get("priorite_defaut", "moyenne")
        priorite, raison = estimer_priorite(texte, defaut)
        return {
            "categorie": categorie,
            "confiance_categorie": round(float(p_cat), 3),
            "alternatives": [{"categorie": c, "probabilite": round(p, 3)} for c, p in list(probas.items())[:3]],
            "priorite": priorite,
            "raison_priorite": raison,
            "confiance": round(confiance, 3),
            "suggestions": [{**s, "score": round(s["score"], 3)} for s in suggestions],
            "latence_ms": round((time.perf_counter() - debut) * 1000, 1),
        }

    def regrouper(self, textes, minimum=3):
        """Regroupe des textes proches (regroupement glouton par similarité cosinus)."""
        if len(textes) < minimum:
            return []
        try:
            enc = self.encodeur_base.ajuster(textes)
            v = enc.encoder(textes)
        except Exception as exc:
            raise ErreurModele(str(exc)) from exc
        sim = v @ v.T
        seuil = enc.seuil_recurrence
        restants = set(range(len(textes)))
        groupes = []
        voisins = (sim >= seuil).sum(axis=1)
        for centre in np.argsort(-voisins, kind="stable"):
            centre = int(centre)
            if centre not in restants:
                continue
            membres = sorted(i for i in restants if sim[centre, i] >= seuil)
            if len(membres) >= minimum:
                restants -= set(membres)
                cohesion = float(np.mean([sim[centre, i] for i in membres]))
                groupes.append({"centre": centre, "membres": membres, "cohesion": round(cohesion, 3)})
        return sorted(groupes, key=lambda g: -len(g["membres"]))
