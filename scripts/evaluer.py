"""Évalue la pertinence du composant intelligent sur data/evaluation.json.

Usage : python -m scripts.evaluer [--moteur transformer|tfidf|tous]
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, f1_score

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import DOSSIER_DONNEES, RACINE, Config  # noqa: E402
from app.ia import MoteurIA, creer_encodeur  # noqa: E402


def charger(nom):
    return json.loads((DOSSIER_DONNEES / nom).read_text("utf-8"))


def texte_requete(description, erreur=""):
    return f"{description}. {erreur}" if erreur else description


def evaluer(moteur):
    categories = charger("categories.json")
    articles = [a for a in charger("connaissances.json")
                if a.get("actif", True) and a.get("visibilite", "public") == "public"]
    jeu = charger("evaluation.json")

    def lancer(texte, systeme="windows", equipement="ordinateur"):
        return moteur.analyser(texte, articles, categories, equipement, systeme)

    lancer("préchauffage")
    vrais, predits, rangs, latences, erreurs = [], [], [], [], []
    for cas in jeu["avec_solution"]:
        r = lancer(texte_requete(cas["texte"], cas.get("erreur", "")), cas.get("systeme", "windows"))
        vrais.append(cas["categorie"])
        predits.append(r["categorie"])
        latences.append(r["latence_ms"])
        refs = [s["article"]["reference"] for s in r["suggestions"]]
        rang = refs.index(cas["article"]) + 1 if cas["article"] in refs else 0
        rangs.append(rang)
        if rang != 1 or r["categorie"] != cas["categorie"]:
            erreurs.append({"texte": cas["texte"], "attendu": f"{cas['categorie']}/{cas['article']}",
                            "obtenu": f"{r['categorie']}/{','.join(refs) or 'repli'}", "confiance": r["confiance"]})

    rejets = 0
    for texte in jeu["sans_solution"]:
        r = lancer(texte)
        latences.append(r["latence_ms"])
        if not r["suggestions"]:
            rejets += 1
        else:
            erreurs.append({"texte": texte, "attendu": "repli",
                            "obtenu": r["suggestions"][0]["article"]["reference"], "confiance": r["confiance"]})

    n, m = len(rangs), len(jeu["sans_solution"])
    acceptes = sum(1 for e in erreurs if e["attendu"] != "repli" and e["obtenu"].endswith("repli"))
    acceptes = n - acceptes
    return {
        **moteur.description,
        "nb_cas_avec_solution": n,
        "nb_cas_sans_solution": m,
        "classification_exactitude": round(accuracy_score(vrais, predits), 3),
        "classification_f1_macro": round(f1_score(vrais, predits, labels=sorted(set(vrais)), average="macro", zero_division=0), 3),
        "recherche_hit_at_1": round(sum(r == 1 for r in rangs) / n, 3),
        "recherche_hit_at_3": round(sum(r > 0 for r in rangs) / n, 3),
        "recherche_mrr": round(sum(1 / r for r in rangs if r) / n, 3),
        "taux_couverture": round(acceptes / n, 3),
        "taux_repli_correct": round(rejets / m, 3),
        "latence_moyenne_ms": round(float(np.mean(latences)), 1),
        "latence_p95_ms": round(float(np.percentile(latences, 95)), 1),
        "erreurs": erreurs,
    }


def rapport_markdown(resultats):
    lignes = [
        ("Exactitude de la classification", "classification_exactitude"),
        ("F1 macro de la classification", "classification_f1_macro"),
        ("Hit@1 (bon article en 1re position)", "recherche_hit_at_1"),
        ("Hit@3 (bon article parmi les suggestions)", "recherche_hit_at_3"),
        ("MRR (rang réciproque moyen)", "recherche_mrr"),
        ("Couverture (cas connus recevant une suggestion)", "taux_couverture"),
        ("Repli correct (cas sans solution escaladés)", "taux_repli_correct"),
        ("Latence moyenne (ms)", "latence_moyenne_ms"),
        ("Latence p95 (ms)", "latence_p95_ms"),
    ]
    r0 = resultats[0]
    md = ["# Métriques de pertinence", "",
          f"Jeu d'évaluation : `data/evaluation.json`, soit {r0['nb_cas_avec_solution']} incidents avec une solution "
          f"attendue et {r0['nb_cas_sans_solution']} demandes sans solution. Ces phrases sont distinctes des exemples "
          f"d'entraînement. Seuil de confiance : {r0['seuil_confiance']}.", "",
          "Commande : `python -m scripts.evaluer --moteur tous`", "",
          "| Métrique | " + " | ".join(r["moteur"] for r in resultats) + " |",
          "|---|" + "---|" * len(resultats)]
    for libelle, cle in lignes:
        md.append(f"| {libelle} | " + " | ".join(str(r[cle]) for r in resultats) + " |")
    md += ["", "Un cas connu envoyé en repli compte comme un échec pour Hit@1, Hit@3 et MRR.", "",
           "Limite : le jeu est petit et rédigé à la main, et le seuil de confiance a été réglé en l'observant. "
           "Ces chiffres sont donc optimistes par rapport à de vrais tickets."]
    for r in resultats:
        md += ["", f"## Erreurs du moteur `{r['moteur']}` ({r['modele']})", ""]
        if not r["erreurs"]:
            md.append("Aucune erreur.")
            continue
        md += ["| Requête | Attendu | Obtenu | Confiance |", "|---|---|---|---|"]
        md += [f"| {e['texte']} | {e['attendu']} | {e['obtenu']} | {e['confiance']} |" for e in r["erreurs"]]
    return "\n".join(md) + "\n"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--moteur", default="tous", choices=["transformer", "tfidf", "tous"])
    p.add_argument("--seuil", type=float, default=Config.seuil_confiance)
    args = p.parse_args()
    moteurs = ["transformer", "tfidf"] if args.moteur == "tous" else [args.moteur]
    resultats = [evaluer(MoteurIA(creer_encodeur(m, Config.modele_embeddings), args.seuil)) for m in moteurs]
    (RACINE / "docs").mkdir(exist_ok=True)
    (RACINE / "docs" / "metriques.json").write_text(json.dumps(resultats, ensure_ascii=False, indent=2), "utf-8")
    rapport = rapport_markdown(resultats)
    (RACINE / "docs" / "metriques.md").write_text(rapport, "utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(rapport)


if __name__ == "__main__":
    main()
