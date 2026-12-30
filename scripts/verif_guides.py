"""Vérifie dans le navigateur l'accueil, les guides pratiques et les écrans de gestion.

Usage : python -m scripts.verif_guides [--captures dossier]
Lance une instance isolée sur une base temporaire.
"""

import argparse
import logging
import os
import secrets
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import Config  # noqa: E402
from app.main import creer_application  # noqa: E402
from scripts.demo_navigateur import Navigateur  # noqa: E402


def parcours(b, url, mdp, cap):
    def taille(w, h=860):
        b.cdp("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=False)

    def sans_debordement():
        assert b.js("document.documentElement.scrollWidth - innerWidth") <= 0, "débordement horizontal"

    def large(nom, sel):
        assert b.js(f"document.querySelector('{sel}').getBoundingClientRect().width / innerWidth") > 0.85, nom
        sans_debordement()
        cap("L-" + nom)

    taille(1536, 730)
    systemes = "[...document.querySelectorAll('[name=systeme]')].map(e => e.value).join()"
    valeur = "document.querySelector('#description').value"
    b.aller(url)
    b.attendre("#f-inc")
    b.verifier("Comment ça marche")
    taille(1960, 960)
    cap("0-accueil-large")
    assert b.js("document.querySelector('#f-inc').getBoundingClientRect().width / innerWidth") > 0.85
    taille(1536, 730)
    cap("0-accueil")
    assert b.js("document.querySelector('#f-inc [type=submit]').getBoundingClientRect().bottom") <= 730, "bouton hors écran"
    taille(708, 690)
    sans_debordement()
    cap("0-accueil-moyen")
    taille(1280)
    b.clic("#f-inc [type=submit]")
    b.verifier("Vous n'avez rien écrit")
    assert b.js(systemes) == "autre,windows,macos,linux"
    b.clic("[data-ex='3']")
    assert "écran bleu" in b.js(valeur)
    b.clic("label:has([value=smartphone])")
    assert b.js(systemes) == "autre,android,ios"
    assert b.js("document.querySelector('#f-inc').elements.systeme.value") == "autre"
    b.clic("[data-ex='4']")
    assert b.js(valeur) == ""
    b.clic("[data-ex='0']")
    b.clic("#ouvrir-err")
    b.saisir("#message_erreur", "Connexion impossible")
    cap("0-accueil-rempli")
    taille(375, 800)
    b.js("scrollTo(0,0)")
    sans_debordement()
    cap("0-accueil-mobile")
    taille(1280)
    b.clic("#f-inc [type=submit]")
    b.attendre("#etape")
    b.verifier("Connexion impossible")
    taille(1960, 960)
    large("diag", ".page-diag")
    b.clic("#humain")
    b.verifier("Votre demande a été envoyée")
    b.aller(url + "/#/tickets")
    b.attendre("[data-t]")
    large("demandes", "#lt")
    b.aller(url + "/#/connaissances")
    b.attendre("[data-a]")
    large("guides", "#la")
    taille(1280)
    b.aller(url + "/#/assistant")
    b.attendre("#nouveau")
    b.clic("#nouveau")
    b.attendre("#f-inc")

    b.aller(url + "/#/connaissances")
    b.attendre("[data-a]")
    b.cdp("Page.reload")
    time.sleep(0.5)
    b.attendre("[data-a]")
    cap("1-guides")
    b.clic("[data-cat=messagerie]")
    b.verifier("4 guides trouvés")
    b.saisir("#q", "zzzz")
    b.verifier("Aucun guide trouvé")
    b.clic("[data-raz]")
    b.verifier("30 guides trouvés")
    b.clic("[data-a]")
    b.clic("dialog li label")
    b.verifier("1 sur 4 faite")
    cap("2-lecture")
    b.clic("[aria-label='Guide suivant']")
    b.verifier("2/30")
    b.clic("dialog [data-fermer]")
    taille(375, 800)
    b.js("scrollTo(0,0)")
    sans_debordement()
    cap("3-mobile")
    taille(1280)

    b.clic("#session button")
    b.saisir("dialog [name=identifiant]", "admin")
    b.saisir("dialog [name=mot_de_passe]", mdp)
    b.clic("dialog [type=submit]")
    b.attendre("[data-t]")
    taille(1960, 960)
    large("tickets", "#lt")
    for lien, sel, nom in [("#/support/recurrences", ".cartes", "recurrences"), ("#/stats", ".stats", "stats"),
                           ("#/admin/journal", "#lj table", "journal"), ("#/admin/comptes", "#zone ul", "comptes"),
                           ("#/admin", "#zone article", "categories"), ("#/support/articles", "#la", "articles")]:
        b.aller(url + "/" + lien)
        b.attendre(sel)
        large(nom, "#zone" if b.js("!!document.querySelector('#zone')") else sel)
    taille(1280)
    b.attendre("[data-e]")
    cap("4-gestion")
    b.clic("#ajout")
    b.clic("dialog [type=submit]")
    b.verifier("4 champs")
    cap("5-erreurs")
    b.saisir("#f-titre", "Téléphone IP sans tonalité")
    b.clic("label:has([value=reseau])")
    b.saisir("#f-resume", "Le téléphone IP du bureau n'émet aucune tonalité.")
    b.saisir("[data-txt]", "Vérifiez le câble.")
    b.clic("#ajout-etape")
    b.saisir("[data-i='1'] [data-txt]", "Redémarrez le téléphone.")
    b.clic("[data-i='1'] [data-m='-1']")
    assert b.js("document.querySelector('[data-txt]').value").startswith("Redémarrez")
    b.clic("dialog [data-fermer]")
    b.verifier("pas enregistrées")
    b.clic("[data-rester]")
    cap("6-editeur")
    b.clic("dialog [type=submit]")
    b.verifier("Article créé")
    b.attendre("[data-b]")
    b.clic("[data-b]")
    b.clic("[data-ok]")
    b.verifier("Article désactivé")
    b.clic("[data-etat=inactif]")
    b.clic("[data-vue=grille]")
    cap("7-grille")
    b.clic("[data-vue=liste]")

    b.clic("nav a[href='#/admin']")
    b.verifier("Nouvelle catégorie")
    cap("8-categories")
    b.clic("#ajout")
    b.saisir("#f-libelle", "Téléphonie fixe")
    assert b.js("document.querySelector('#f-code').value") == "telephonie_fixe"
    b.clic("dialog [type=submit]")
    b.verifier("Catégorie enregistrée")
    b.clic("a[href='#/admin/comptes']")
    b.verifier("Nouveau compte")
    b.clic("#ajout")
    b.saisir("#f-nom", "Support Deux")
    b.saisir("#f-identifiant", "support2")
    b.saisir("#f-mot_de_passe", secrets.token_urlsafe(10))
    cap("9-compte")
    b.clic("dialog [type=submit]")
    b.verifier("@support2")
    b.clic("a[href='#/admin/articles']")
    b.attendre("[data-e]")
    taille(375, 800)
    sans_debordement()
    b.clic("[data-e]")
    b.attendre("#f-titre")
    cap("10-editeur-mobile")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--captures")
    a = ap.parse_args()
    logging.getLogger("assistant").setLevel(logging.ERROR)
    tmp = tempfile.mkdtemp()
    mdp = secrets.token_urlsafe(12)
    app = creer_application(Config(base_de_donnees=os.path.join(tmp, "t.db"), secret_key=secrets.token_hex(16),
                                   admin_mot_de_passe=mdp, moteur="tfidf", limite_active=False))
    srv = uvicorn.Server(uvicorn.Config(app, port=8766, log_level="error"))
    threading.Thread(target=srv.run, daemon=True).start()
    while not srv.started:
        time.sleep(0.1)
    nav = Navigateur(os.path.join(tmp, "profil"), 9334)

    def cap(nom):
        if a.captures:
            Path(a.captures).mkdir(parents=True, exist_ok=True)
            time.sleep(0.5)
            Path(a.captures, f"{nom}.png").write_bytes(nav.capture())

    try:
        parcours(nav, "http://127.0.0.1:8766", mdp, cap)
        assert not nav.erreurs, nav.erreurs
        print("Parcours guides et gestion réussi.")
    except Exception:
        cap("erreur")
        print(nav.erreurs)
        raise
    finally:
        nav.fermer()
        srv.should_exit = True
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
