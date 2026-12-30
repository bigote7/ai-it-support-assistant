"""Parcours de bout en bout dans Chrome/Edge sans interface, avec vidéo facultative.

Dépendances facultatives : pip install websocket-client opencv-python pillow
Usage : python -m scripts.demo_navigateur [--video docs/demo.webm] [--captures dossier]
Le script lance sa propre instance sur une base temporaire.
"""

import argparse
import base64
import io
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import httpx
import uvicorn
import websocket

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import Config  # noqa: E402
from app.main import creer_application  # noqa: E402

L, H, BANDE = 1280, 720, 64
NAVIGATEURS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
               r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
               "google-chrome", "chromium", "msedge"]


class Navigateur:
    def __init__(self, profil, port=9333):
        exe = next(p for p in NAVIGATEURS if os.path.exists(p) or shutil.which(p))
        self.proc = subprocess.Popen([exe, "--headless=new", f"--remote-debugging-port={port}",
                                      f"--user-data-dir={profil}", f"--window-size={L},{H}",
                                      "--remote-allow-origins=*", "--hide-scrollbars", "about:blank"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                pages = httpx.get(f"http://127.0.0.1:{port}/json").json()
                page = next(p for p in pages if p["type"] == "page")
                break
            except Exception:
                time.sleep(0.2)
        self.ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=30)
        self.n, self.erreurs = 0, []
        self.cdp("Runtime.enable")
        self.cdp("Emulation.setDeviceMetricsOverride", width=L, height=H, deviceScaleFactor=1, mobile=False)

    def cdp(self, methode, **params):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": methode, "params": params}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("method") == "Runtime.exceptionThrown":
                self.erreurs.append(m["params"]["exceptionDetails"].get("exception", {}).get("description", "erreur JS"))
            if m.get("id") == self.n:
                if "error" in m:
                    raise RuntimeError(m["error"])
                return m["result"]

    def js(self, code):
        r = self.cdp("Runtime.evaluate", expression=code, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in r:
            raise RuntimeError(f"{code}: {r['exceptionDetails']}")
        return r["result"].get("value")

    def attendre(self, sel, delai=10):
        fin = time.time() + delai
        while time.time() < fin:
            if self.js(f"!!document.querySelector({json.dumps(sel)})"):
                return
            time.sleep(0.1)
        raise AssertionError(f"Élément absent : {sel}\n{self.texte()[:600]}")

    def texte(self):
        return self.js("document.body.innerText")

    def verifier(self, attendu, delai=8):
        fin = time.time() + delai
        while time.time() < fin:
            if attendu in self.texte():
                return
            time.sleep(0.1)
        raise AssertionError(f"Texte absent : {attendu}\n{self.texte()[:800]}")

    def clic(self, sel):
        self.attendre(sel)
        x, y = self.js(f"""(() => {{ const e = document.querySelector({json.dumps(sel)});
            e.scrollIntoView({{block: 'center', behavior: 'instant'}}); const r = e.getBoundingClientRect();
            return [r.x + r.width / 2, r.y + r.height / 2]; }})()""")
        for t in ("mousePressed", "mouseReleased"):
            self.cdp("Input.dispatchMouseEvent", type=t, x=x, y=y, button="left", clickCount=1)
        time.sleep(0.25)

    def saisir(self, sel, valeur):
        self.clic(sel)
        self.js(f"document.querySelector({json.dumps(sel)}).select()")
        self.cdp("Input.insertText", text=valeur)

    def choisir(self, sel, valeur):
        self.attendre(sel)
        self.js(f"""(() => {{ const e = document.querySelector({json.dumps(sel)}); e.value = {json.dumps(valeur)};
            e.dispatchEvent(new Event('change')); }})()""")

    def aller(self, url):
        self.cdp("Page.navigate", url=url)
        time.sleep(0.6)

    def capture(self):
        return base64.b64decode(self.cdp("Page.captureScreenshot", format="png")["data"])

    def fermer(self):
        self.ws.close()
        self.proc.terminate()


class Enregistreur:
    def __init__(self, nav, video=None, captures=None):
        self.nav, self.captures, self.w, self.i = nav, captures, None, 0
        if captures:
            Path(captures).mkdir(parents=True, exist_ok=True)
        if video:
            import cv2
            from PIL import ImageFont
            self.w = cv2.VideoWriter(video, cv2.VideoWriter_fourcc(*"VP90"), 4, (L, H + BANDE))
            if not self.w.isOpened():
                self.w = cv2.VideoWriter(video, cv2.VideoWriter_fourcc(*"VP80"), 4, (L, H + BANDE))
            try:
                self.police = ImageFont.truetype("segoeui.ttf", 26)
            except OSError:
                self.police = ImageFont.load_default(26)

    def plan(self, legende, duree=3.5):
        print("•", legende)
        if not (self.w or self.captures):
            return
        time.sleep(0.6)
        png = self.nav.capture()
        self.i += 1
        if self.captures:
            Path(self.captures, f"{self.i:02d}.png").write_bytes(png)
        if self.w:
            import numpy as np
            from PIL import Image, ImageDraw
            img = Image.new("RGB", (L, H + BANDE), (16, 41, 43))
            img.paste(Image.open(io.BytesIO(png)).convert("RGB"), (0, 0))
            ImageDraw.Draw(img).text((L / 2, H + BANDE / 2), legende, font=self.police, fill="white", anchor="mm")
            trame = np.array(img)[:, :, ::-1].copy()
            for _ in range(int(duree * 4)):
                self.w.write(trame)

    def fin(self):
        if self.w:
            self.w.release()


def scenario(b, rec, url, mdp):
    p = rec.plan
    b.aller(url)
    b.attendre("#f-inc")
    p("AssistIT : assistant intelligent de diagnostic informatique", 3)
    b.clic("#f-inc [type=submit]")
    b.verifier("5 caractères minimum")
    p("Une description vide est refusée", 2.5)

    # Parcours résolu
    b.saisir("[name=message_erreur]", "Impossible de se connecter à ce réseau")
    b.saisir("[name=description]", "Mon ordinateur n'arrive plus à se connecter au Wi-Fi du bureau")
    p("1. L'utilisateur décrit son incident")
    b.clic("#f-inc [type=submit]")
    b.attendre("#etape")
    b.verifier("Réseau et connexion")
    b.js("window.scrollTo(0,0)")
    p("2. L'assistant identifie la catégorie et la priorité", 4)
    b.js("document.querySelector('#etape').scrollIntoView({block:'center',behavior:'instant'})")
    p("3. Les étapes sont présentées une par une, avec l'article source", 4)
    b.clic(".bulle [data-source]")
    b.attendre("dialog[open]")
    p("L'article source peut être consulté", 3)
    b.clic(".fermer")
    b.clic("#non")
    b.verifier("Étape 2 sur")
    p("« Toujours en panne » fait passer à l'étape suivante", 3)
    b.clic("#oui")
    b.clic("[data-n='5']")
    p("4. Le problème est résolu : l'utilisateur évalue la procédure", 3)
    b.clic("#f-avis [type=submit]")
    b.verifier("Ravi d'avoir pu vous aider")
    p("L'incident est clôturé sans intervention humaine", 3)

    # Parcours escaladé
    b.clic("#nouveau")
    b.clic("[data-ex='1']")
    b.clic("#f-inc [type=submit]")
    b.attendre("#etape")
    b.verifier("Impression")
    while b.js("!!document.querySelector('#suiv')"):
        b.clic("#non")
    p("5. Autre cas : le problème persiste après la dernière étape", 3)
    b.clic("#non")
    b.clic("[data-n='2']")
    b.clic("[name=obsolete]")
    b.saisir("[name=commentaire]", "Le capot décrit n'existe pas sur ce modèle")
    p("L'utilisateur signale une procédure obsolète", 3)
    b.clic("#f-avis [type=submit]")
    if b.js("!!document.querySelector('#humain')"):
        b.clic("#humain")
    b.verifier("créé")
    p("6. Un ticket est créé pour le support", 3)

    # Repli
    b.clic("#nouveau")
    b.clic("[data-ex='4']")
    b.clic("#f-inc [type=submit]")
    b.verifier("aucune procédure suffisamment fiable")
    b.js("window.scrollTo(0,0)")
    p("7. Cas inconnu : réponse de repli et escalade automatique", 4.5)
    b.clic("nav a[href='#/tickets']")
    b.attendre("[data-t]")
    p("8. Page de suivi des tickets", 3.5)
    b.clic("nav a[href='#/connaissances']")
    b.attendre("[data-a]")
    b.choisir("#fc", "messagerie")
    p("Base de connaissances consultable par tous", 3)

    # Technicien
    def connexion(ident):
        b.clic("#session button")
        b.saisir("dialog [name=identifiant]", ident)
        b.saisir("dialog [name=mot_de_passe]", mdp)
        b.clic("dialog [type=submit]")
        b.attendre("[data-t]")

    connexion("technicien")
    p("9. Espace technicien : file des tickets triée par priorité", 3.5)
    b.saisir("#q", "feuille est coincée")
    b.clic("[data-t]")
    b.verifier("Procédures essayées")
    b.choisir("dialog [name=statut]", "resolu")
    b.saisir("dialog [name=resolution]", "Retirer le bac arrière et dégager la feuille.")
    p("Le technicien voit les essais effectués et saisit la résolution", 4)
    b.clic("dialog [type=submit]")
    b.verifier("Ticket mis à jour")
    b.clic("a[href='#/support/articles']")
    b.choisir("#fs", "signale")
    b.attendre("[data-e]")
    p("Les articles signalés comme obsolètes sont repérables", 3)
    b.clic("#ajout")
    b.saisir("dialog [name=titre]", "Téléphone IP sans tonalité")
    b.saisir("dialog [name=resume]", "Le téléphone IP du bureau n'émet aucune tonalité.")
    b.saisir("dialog [name=etapes]", "Vérifiez le câble réseau du téléphone.")
    b.clic("dialog [type=submit]")
    b.verifier("Article enregistré")
    b.clic("a[href='#/support/recurrences']")
    b.verifier("tickets analysés")
    p("10. Détection des problèmes récurrents dans l'historique", 4)
    b.clic("nav a[href='#/stats']")
    b.verifier("Taux de résolution assistée")
    b.js("document.querySelector('#toast').className=''")
    p("11. Statistiques : taux de résolution et incidents fréquents", 4.5)
    b.clic("#session button")

    # Retour utilisateur
    b.clic("nav a[href='#/tickets']")
    b.attendre("[data-t]")
    b.js("[...document.querySelectorAll('[data-t]')].find(e => e.innerText.includes('coincée')).click()")
    b.verifier("Réponse du support")
    p("L'utilisateur consulte la réponse du technicien", 3)
    b.clic(".fermer")

    # Admin
    connexion("admin")
    b.clic("nav a[href='#/admin']")
    b.attendre("#ajout")
    b.js("document.querySelector('#toast').className=''")
    p("12. Administration des catégories", 3)
    b.clic("#ajout")
    b.saisir("dialog [name=code]", "telephonie")
    b.saisir("dialog [name=libelle]", "Téléphonie")
    b.clic("dialog [type=submit]")
    b.verifier("Catégorie enregistrée")
    b.clic("a[href='#/admin/comptes']")
    b.verifier("Nouveau compte")
    b.clic("#ajout")
    b.saisir("dialog [name=identifiant]", "support2")
    b.saisir("dialog [name=nom]", "Support niveau 2")
    b.saisir("dialog [name=mot_de_passe]", secrets.token_urlsafe(9))
    b.clic("dialog [type=submit]")
    b.verifier("Support niveau 2")
    p("Gestion des comptes du support", 3)
    b.clic("a[href='#/admin/articles']")
    b.clic("[data-b]")
    b.verifier("Réactiver")
    p("Désactivation d'un article", 3)
    b.clic("a[href='#/admin/journal']")
    b.attendre("#lj table")
    b.js("document.querySelector('#toast').className=''")
    p("13. Chaque appel à l'API est tracé dans le journal", 3.5)
    b.aller(url + "/docs")
    time.sleep(2)
    p("Documentation interactive de l'API (OpenAPI)", 3.5)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--video")
    ap.add_argument("--captures")
    a = ap.parse_args()
    tmp = tempfile.mkdtemp()
    mdp = secrets.token_urlsafe(12)
    app = creer_application(Config(base_de_donnees=os.path.join(tmp, "demo.db"), secret_key=secrets.token_hex(16),
                                   admin_mot_de_passe=mdp, technicien_mot_de_passe=mdp, limite_active=False))
    srv = uvicorn.Server(uvicorn.Config(app, port=8765, log_level="error"))
    threading.Thread(target=srv.run, daemon=True).start()
    while not srv.started:
        time.sleep(0.1)
    nav = Navigateur(os.path.join(tmp, "profil"))
    rec = Enregistreur(nav, a.video, a.captures)
    try:
        scenario(nav, rec, "http://127.0.0.1:8765", mdp)
        assert not nav.erreurs, nav.erreurs
        print("Parcours complet réussi.")
    finally:
        rec.fin()
        nav.fermer()
        srv.should_exit = True
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
