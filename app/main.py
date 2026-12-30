"""API REST de l'assistant de diagnostic informatique."""

import logging
import secrets
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Body, Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import schemas as s
from .config import Config
from .db import Base, maintenant
from .demo import generer_historique, initialiser_connaissances
from .ia import MoteurIA, creer_encodeur
from .securite import LimiteurDebit, creer_jeton, hacher_mot_de_passe, lire_jeton, verifier_mot_de_passe
from .services import ErreurMetier, Service, est_support

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
logger = logging.getLogger("assistant")
STATIQUE = Path(__file__).parent / "static"
PREFIXE = "/api/v1"

DESCRIPTION = """
API de l'assistant intelligent de diagnostic informatique.

**Authentification** : `POST /api/v1/auth/invite` délivre un jeton utilisateur anonyme (sans mot de passe).
`POST /api/v1/auth/connexion` authentifie un technicien ou un administrateur.
Collez ensuite le jeton dans le bouton **Authorize**.

Chaque réponse porte un en-tête `X-Request-ID` permettant de retrouver l'appel dans le journal.
"""


def erreur(code, message, details=None, entetes=None, requete_id=None):
    corps = {"code": code, "message": message}
    if details:
        corps["details"] = details
    if requete_id:
        corps["requete_id"] = requete_id
    return JSONResponse({"erreur": corps}, status_code=code, headers=entetes)


def creer_application(config: Config | None = None, moteur: MoteurIA | None = None) -> FastAPI:
    config = config or Config.depuis_env()
    secret = config.secret_key
    if not secret:
        secret = secrets.token_urlsafe(48)
        logger.warning("SECRET_KEY absente : clé éphémère générée, les sessions expireront au redémarrage.")

    base = Base(config.base_de_donnees)
    with base.connexion() as c:
        initialiser_connaissances(c)
        for ident, mdp, role, nom in [
            (config.admin_identifiant, config.admin_mot_de_passe, "administrateur", "Administrateur"),
            (config.technicien_identifiant, config.technicien_mot_de_passe, "technicien", "Technicien support"),
        ]:
            ident = ident.lower()
            if c.un("SELECT id FROM comptes WHERE identifiant = ?", ident):
                continue
            if not mdp:
                logger.warning("Compte %s non créé : mot de passe absent de la configuration.", ident)
                continue
            c.inserer("comptes", identifiant=ident, nom=nom, empreinte=hacher_mot_de_passe(mdp), role=role, cree_le=maintenant())
        if config.donnees_demo:
            generer_historique(c, config.technicien_identifiant.lower())

    if moteur is None:
        logger.info("Chargement du moteur d'IA (%s)...", config.moteur)
        moteur = MoteurIA(creer_encodeur(config.moteur, config.modele_embeddings),
                          config.seuil_confiance, config.nb_suggestions)
    service = Service(base, moteur)
    with base.connexion() as c:
        service.analyser(c, "préchauffage du modèle")

    limiteur = LimiteurDebit(config.limite_active)
    empreinte_factice = hacher_mot_de_passe(secrets.token_hex(8))
    app = FastAPI(title="Assistant de diagnostic informatique", version="1.0.0", description=DESCRIPTION)
    app.state.service, app.state.base, app.state.config = service, base, config
    api = APIRouter(prefix=PREFIXE)
    porteur = HTTPBearer(auto_error=False)

    # --- Traçabilité et limitation -------------------------------------------
    def ip(request):
        return request.client.host if request.client else "inconnu"

    @app.middleware("http")
    async def tracer(request: Request, suite):
        chemin = request.url.path
        if not chemin.startswith(PREFIXE):
            rep = await suite(request)
            rep.headers["X-Content-Type-Options"] = "nosniff"
            rep.headers["Cache-Control"] = "no-cache"
            if chemin == "/" or chemin.startswith("/static"):
                rep.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:"
            return rep
        rid = uuid.uuid4().hex[:16]
        request.state.rid, request.state.acteur = rid, None
        debut = time.perf_counter()
        attente = limiteur.autoriser(f"g:{ip(request)}", config.limite_par_minute)
        if attente:
            rep = erreur(429, "Trop de requêtes. Réessayez dans un instant.", entetes={"Retry-After": str(attente)}, requete_id=rid)
        elif int(request.headers.get("content-length") or 0) > 64_000:
            rep = erreur(413, "Contenu trop volumineux.", requete_id=rid)
        else:
            try:
                rep = await suite(request)
            except Exception:
                logger.exception("[%s] Erreur interne", rid)
                rep = erreur(500, "Erreur interne du serveur.", requete_id=rid)
        duree = round((time.perf_counter() - debut) * 1000, 1)
        rep.headers["X-Request-ID"] = rid
        rep.headers["X-Content-Type-Options"] = "nosniff"
        rep.headers["Cache-Control"] = "no-store"
        acteur = request.state.acteur or {"id": "anonyme", "role": "anonyme"}
        logger.info("[%s] %s %s -> %s (%.1f ms, %s)", rid, request.method, chemin, rep.status_code, duree, acteur["id"])
        try:
            with base.connexion() as c:
                c.inserer("journal", requete_id=rid, horodatage=maintenant(), methode=request.method, chemin=chemin[:200],
                          statut=rep.status_code, duree_ms=duree, acteur=acteur["id"], role=acteur["role"])
        except sqlite3.Error:
            logger.exception("Écriture du journal impossible")
        return rep

    def limiter(nom, limite):
        def dep(request: Request):
            attente = limiteur.autoriser(f"{nom}:{ip(request)}", limite)
            if attente:
                raise ErreurMetier(429, f"Trop de requêtes. Réessayez dans {attente} s.")
        return Depends(dep)

    limite_ia = limiter("ia", config.limite_ia_par_minute)
    limite_auth = limiter("auth", config.limite_connexion_par_minute)

    @app.exception_handler(ErreurMetier)
    async def _metier(request, exc):
        return erreur(exc.code, exc.message, requete_id=getattr(request.state, "rid", None))

    @app.exception_handler(StarletteHTTPException)
    async def _http(request, exc):
        msg = {404: "Ressource introuvable.", 405: "Méthode non autorisée."}.get(exc.status_code, str(exc.detail))
        return erreur(exc.status_code, msg, requete_id=getattr(request.state, "rid", None))

    @app.exception_handler(RequestValidationError)
    async def _validation(request, exc):
        details = [{"champ": ".".join(str(x) for x in e["loc"] if x != "body"),
                    "message": e["msg"].removeprefix("Value error, ")} for e in exc.errors()]
        return erreur(422, "Données invalides.", details, requete_id=getattr(request.state, "rid", None))

    # --- Authentification ----------------------------------------------------
    def acteur_optionnel(request: Request, cred: Optional[HTTPAuthorizationCredentials] = Depends(porteur)):
        if cred is None:
            return None
        charge = lire_jeton(cred.credentials, secret)
        if not charge:
            raise ErreurMetier(401, "Session invalide ou expirée.")
        if charge.get("type") == "invite":
            acteur = {"id": charge["sub"], "identifiant": charge["sub"], "nom": "Utilisateur", "role": "utilisateur"}
        else:
            with base.connexion() as c:
                compte = c.un("SELECT * FROM comptes WHERE id = ?", charge.get("sub"))
            if not compte or not compte["actif"]:
                raise ErreurMetier(401, "Compte désactivé ou introuvable.")
            acteur = {"id": f"compte-{compte['id']}", "compte_id": compte["id"], "identifiant": compte["identifiant"],
                      "nom": compte["nom"], "role": compte["role"]}
        request.state.acteur = acteur
        return acteur

    def acteur_requis(acteur=Depends(acteur_optionnel)):
        if acteur is None:
            raise ErreurMetier(401, "Authentification requise.")
        return acteur

    def support(acteur=Depends(acteur_requis)):
        if not est_support(acteur):
            raise ErreurMetier(403, "Accès réservé aux techniciens.")
        return acteur

    def admin(acteur=Depends(acteur_requis)):
        if acteur["role"] != "administrateur":
            raise ErreurMetier(403, "Accès réservé aux administrateurs.")
        return acteur

    @api.get("/sante", tags=["Supervision"], summary="État du service")
    def sante():
        return {"statut": "ok", **moteur.description}

    @api.post("/auth/invite", status_code=201, tags=["Authentification"], dependencies=[limiter("invite", 30)],
              summary="Ouvrir une session utilisateur anonyme")
    def invite(request: Request):
        sub = f"invite-{secrets.token_hex(8)}"
        request.state.acteur = {"id": sub, "role": "utilisateur"}
        return {"jeton": creer_jeton({"sub": sub, "type": "invite"}, secret, 30 * 86400),
                "role": "utilisateur", "nom": "Utilisateur", "identifiant": sub}

    @api.post("/auth/connexion", tags=["Authentification"], dependencies=[limite_auth],
              summary="Connexion technicien ou administrateur")
    def connexion(d: s.ConnexionIn, request: Request):
        with base.connexion() as c:
            compte = c.un("SELECT * FROM comptes WHERE identifiant = ?", d.identifiant.lower())
        ok = verifier_mot_de_passe(d.mot_de_passe, compte["empreinte"] if compte else empreinte_factice)
        if not compte or not ok or not compte["actif"]:
            raise ErreurMetier(401, "Identifiant ou mot de passe incorrect.")
        request.state.acteur = {"id": f"compte-{compte['id']}", "role": compte["role"]}
        return {"jeton": creer_jeton({"sub": compte["id"], "type": "compte"}, secret, config.duree_session_minutes * 60),
                "role": compte["role"], "nom": compte["nom"], "identifiant": compte["identifiant"]}

    @api.get("/auth/moi", tags=["Authentification"], summary="Profil de la session courante")
    def moi(a=Depends(acteur_requis)):
        return {k: a[k] for k in ("identifiant", "nom", "role")}

    # --- Incidents et assistance ---------------------------------------------
    @api.post("/incidents", status_code=201, tags=["Incidents"], dependencies=[limite_ia],
              summary="Créer un incident et le catégoriser")
    def creer_incident(d: s.IncidentIn, a=Depends(acteur_requis)):
        return service.creer_incident(d.model_dump(), a)

    @api.get("/incidents", tags=["Incidents"], summary="Lister les incidents visibles")
    def lister_incidents(limite: int = Query(50, ge=1, le=200), a=Depends(acteur_requis)):
        return service.lister_incidents(a, limite)

    @api.get("/incidents/{id}", tags=["Incidents"], summary="Consulter un incident")
    def lire_incident(id: int, a=Depends(acteur_requis)):
        return service.lire_incident(id, a)

    @api.post("/incidents/{id}/escalader", status_code=201, tags=["Incidents"], summary="Transférer au support humain")
    def escalader(id: int, d: Optional[s.EscaladeIn] = Body(None), a=Depends(acteur_requis)):
        return service.escalader(id, d.commentaire if d else "", a)

    @api.post("/assistance/rechercher", tags=["Assistance"], dependencies=[limite_ia],
              summary="Rechercher des solutions adaptées",
              description="Avec `incident_id`, une confiance insuffisante crée automatiquement un ticket. "
                          "Avec `texte`, la recherche est libre et n'enregistre rien.")
    def rechercher(d: s.RechercheIn, a=Depends(acteur_requis)):
        return service.rechercher(d.model_dump(), a)

    @api.post("/assistance/feedback", status_code=201, tags=["Assistance"], summary="Enregistrer le résultat de l'assistance",
              description="Si la dernière suggestion échoue, un ticket est créé automatiquement.")
    def feedback(d: s.FeedbackIn, a=Depends(acteur_requis)):
        return service.feedback(d.model_dump(), a)

    # --- Tickets -------------------------------------------------------------
    @api.get("/tickets", tags=["Tickets"], summary="Lister les tickets (les siens, ou tous pour le support)")
    def lister_tickets(statut: Optional[s.StatutTicket] = None, a=Depends(acteur_requis)):
        return service.lister_tickets(a, statut)

    @api.get("/tickets/{id}", tags=["Tickets"], summary="Détail d'un ticket")
    def lire_ticket(id: int, a=Depends(acteur_requis)):
        return service.lire_ticket(id, a)

    @api.patch("/tickets/{id}", tags=["Tickets"], summary="Traiter un ticket")
    def modifier_ticket(id: int, d: s.TicketMaj, a=Depends(support)):
        return service.modifier_ticket(id, d.model_dump(exclude_none=True), a)

    # --- Connaissances -------------------------------------------------------
    _SQL_ART = """SELECT a.*, COALESCE(k.libelle, a.categorie) categorie_libelle,
        (SELECT COUNT(*) FROM feedbacks f WHERE f.article_id = a.id AND f.obsolete = 1 AND f.traite = 0) signalements,
        (SELECT ROUND(AVG(f.note), 1) FROM feedbacks f WHERE f.article_id = a.id) note_moyenne
        FROM articles a LEFT JOIN categories k ON k.code = a.categorie"""

    def verifier_categorie(c, code):
        if not c.un("SELECT code FROM categories WHERE code = ? AND actif = 1", code):
            raise ErreurMetier(422, f"Catégorie inconnue ou inactive : {code}.")

    def article_ou_404(c, id):
        art = c.un(_SQL_ART + " WHERE a.id = ?", id)
        if not art:
            raise ErreurMetier(404, "Article introuvable.")
        return art

    def vue_publique(art):
        return {k: v for k, v in art.items() if k not in ("signalements", "auteur")}

    @api.get("/connaissances", tags=["Connaissances"], summary="Lister les articles autorisés")
    def lister_articles(categorie: Optional[str] = None, q: Optional[str] = Query(None, max_length=100),
                        inclure_inactifs: bool = False, a=Depends(acteur_optionnel)):
        interne = a is not None and est_support(a)
        if inclure_inactifs and not interne:
            raise ErreurMetier(403 if a else 401, "Accès réservé aux techniciens.")
        conds, params = [], []
        if not inclure_inactifs:
            conds.append("a.actif = 1")
        if not interne:
            conds += ["a.visibilite = 'public'", "k.actif = 1"]
        if categorie:
            conds.append("a.categorie = ?"); params.append(categorie)
        if q:
            conds.append("(a.titre LIKE ? OR a.resume LIKE ? OR a.mots_cles LIKE ? OR a.reference LIKE ?)")
            params += [f"%{q}%"] * 4
        sql = _SQL_ART + (" WHERE " + " AND ".join(conds) if conds else "") + " ORDER BY a.id"
        with base.connexion() as c:
            arts = c.tous(sql, *params)
        return arts if interne else [vue_publique(x) for x in arts]

    @api.get("/connaissances/{id}", tags=["Connaissances"], summary="Consulter un article")
    def lire_article(id: int, a=Depends(acteur_optionnel)):
        with base.connexion() as c:
            art = article_ou_404(c, id)
            if a is not None and est_support(a):
                art["avis"] = c.tous("""SELECT note, obsolete, commentaire, cree_le FROM feedbacks WHERE article_id = ?
                    AND (commentaire != '' OR obsolete = 1) ORDER BY id DESC LIMIT 5""", id)
                return art
            cat = c.un("SELECT actif FROM categories WHERE code = ?", art["categorie"])
        if not art["actif"] or art["visibilite"] != "public" or not cat or not cat["actif"]:
            raise ErreurMetier(404, "Article introuvable.")
        return vue_publique(art)

    @api.post("/connaissances", status_code=201, tags=["Connaissances"], summary="Ajouter un article (technicien, administrateur)")
    def creer_article(d: s.ArticleIn, a=Depends(support)):
        with base.connexion() as c:
            verifier_categorie(c, d.categorie)
            n = c.valeur("SELECT COALESCE(MAX(id), 0) + 1 FROM articles")
            t = maintenant()
            i = c.inserer("articles", reference=f"KB-{n:03d}", **d.model_dump(), auteur=a["identifiant"], cree_le=t, modifie_le=t)
            return article_ou_404(c, i)

    @api.patch("/connaissances/{id}", tags=["Connaissances"], summary="Modifier un article",
               description="Le champ `actif` est réservé aux administrateurs. Une modification de contenu solde les signalements d'obsolescence.")
    def modifier_article(id: int, d: s.ArticleMaj, a=Depends(support)):
        maj = d.model_dump(exclude_none=True)
        if "actif" in maj and a["role"] != "administrateur":
            raise ErreurMetier(403, "Seul un administrateur peut activer ou désactiver un article.")
        with base.connexion() as c:
            art = article_ou_404(c, id)
            if "categorie" in maj:
                verifier_categorie(c, maj["categorie"])
            if set(maj) - {"actif"}:
                maj["version"] = art["version"] + 1
                c.executer("UPDATE feedbacks SET traite = 1 WHERE article_id = ? AND obsolete = 1", id)
            c.modifier("articles", "id", id, **maj, modifie_le=maintenant())
            return article_ou_404(c, id)

    @api.delete("/connaissances/{id}", tags=["Connaissances"], summary="Désactiver un article (administrateur)")
    def desactiver_article(id: int, a=Depends(admin)):
        with base.connexion() as c:
            article_ou_404(c, id)
            c.modifier("articles", "id", id, actif=False, modifie_le=maintenant())
            return article_ou_404(c, id)

    # --- Statistiques --------------------------------------------------------
    @api.get("/statistiques", tags=["Statistiques"], summary="Indicateurs d'activité et de résolution")
    def statistiques(a=Depends(support)):
        return service.statistiques()

    @api.get("/statistiques/recurrences", tags=["Statistiques"], dependencies=[limite_ia],
             summary="Détecter les problèmes récurrents dans l'historique des tickets")
    def recurrences(jours: int = Query(30, ge=1, le=365), minimum: int = Query(3, ge=2, le=50), a=Depends(support)):
        return service.recurrences(jours, minimum)

    # --- Administration ------------------------------------------------------
    @api.get("/categories", tags=["Catégories"], summary="Lister les catégories")
    def lister_categories(inclure_inactives: bool = False, a=Depends(acteur_optionnel)):
        with base.connexion() as c:
            if inclure_inactives and a and est_support(a):
                return c.tous("SELECT * FROM categories ORDER BY libelle")
            return c.tous("SELECT * FROM categories WHERE actif = 1 ORDER BY libelle")

    @api.post("/categories", status_code=201, tags=["Catégories"], summary="Créer une catégorie (administrateur)")
    def creer_categorie(d: s.CategorieIn, a=Depends(admin)):
        with base.connexion() as c:
            if d.code == "indeterminee" or c.un("SELECT code FROM categories WHERE code = ?", d.code):
                raise ErreurMetier(409, "Ce code de catégorie est déjà utilisé.")
            c.inserer("categories", **d.model_dump())
            return c.un("SELECT * FROM categories WHERE code = ?", d.code)

    @api.patch("/categories/{code}", tags=["Catégories"], summary="Modifier ou désactiver une catégorie (administrateur)")
    def modifier_categorie(code: str, d: s.CategorieMaj, a=Depends(admin)):
        with base.connexion() as c:
            if not c.un("SELECT code FROM categories WHERE code = ?", code):
                raise ErreurMetier(404, "Catégorie introuvable.")
            c.modifier("categories", "code", code, **d.model_dump(exclude_none=True))
            return c.un("SELECT * FROM categories WHERE code = ?", code)

    _SQL_COMPTE = "SELECT id, identifiant, nom, role, actif, cree_le FROM comptes"

    @api.get("/comptes", tags=["Administration"], summary="Lister les comptes")
    def lister_comptes(a=Depends(admin)):
        with base.connexion() as c:
            return c.tous(_SQL_COMPTE + " ORDER BY id")

    @api.post("/comptes", status_code=201, tags=["Administration"], summary="Créer un compte")
    def creer_compte(d: s.CompteIn, a=Depends(admin)):
        with base.connexion() as c:
            if c.un("SELECT id FROM comptes WHERE identifiant = ?", d.identifiant):
                raise ErreurMetier(409, "Cet identifiant existe déjà.")
            i = c.inserer("comptes", identifiant=d.identifiant, nom=d.nom, role=d.role,
                          empreinte=hacher_mot_de_passe(d.mot_de_passe), cree_le=maintenant())
            return c.un(_SQL_COMPTE + " WHERE id = ?", i)

    @api.patch("/comptes/{id}", tags=["Administration"], summary="Modifier ou désactiver un compte")
    def modifier_compte(id: int, d: s.CompteMaj, a=Depends(admin)):
        maj = d.model_dump(exclude_none=True)
        if id == a["compte_id"] and (maj.get("actif") is False or maj.get("role", "administrateur") != "administrateur"):
            raise ErreurMetier(409, "Vous ne pouvez pas retirer vos propres droits d'administration.")
        if "mot_de_passe" in maj:
            maj["empreinte"] = hacher_mot_de_passe(maj.pop("mot_de_passe"))
        with base.connexion() as c:
            if not c.un("SELECT id FROM comptes WHERE id = ?", id):
                raise ErreurMetier(404, "Compte introuvable.")
            c.modifier("comptes", "id", id, **maj)
            return c.un(_SQL_COMPTE + " WHERE id = ?", id)

    @api.get("/journal", tags=["Administration"], summary="Journal des appels à l'API")
    def journal(limite: int = Query(100, ge=1, le=500), requete_id: Optional[str] = None, a=Depends(admin)):
        with base.connexion() as c:
            if requete_id:
                return c.tous("SELECT * FROM journal WHERE requete_id = ?", requete_id)
            return c.tous("SELECT * FROM journal ORDER BY id DESC LIMIT ?", limite)

    app.include_router(api)

    @app.get("/", include_in_schema=False)
    def accueil():
        return FileResponse(STATIQUE / "index.html")

    app.mount("/static", StaticFiles(directory=STATIQUE, check_dir=False), name="static")
    return app
