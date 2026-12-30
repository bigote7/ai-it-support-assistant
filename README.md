# Mini-projet 12 : assistant intelligent de diagnostic et d'assistance informatique

AssistIT catégorise un incident informatique, retrouve les procédures adaptées dans une base de connaissances, guide l'utilisateur étape par étape et crée un ticket pour le support lorsque le problème persiste.

## Démarrage

Prérequis : Python 3.10 ou plus récent.

```bash
pip install -r requirements.txt
python run.py
```

- Interface : http://127.0.0.1:8012
- Documentation interactive de l'API : http://127.0.0.1:8012/docs

Au premier lancement, `run.py` crée le fichier `.env` avec une clé et des mots de passe aléatoires. Les comptes du support sont :

| Compte | Identifiant | Mot de passe |
|---|---|---|
| Administrateur | `admin` | valeur de `ADMIN_PASSWORD` dans `.env` |
| Technicien | `technicien` | valeur de `TECH_PASSWORD` dans `.env` |

Cliquez sur **Espace support** en haut à droite pour vous connecter. Les utilisateurs n'ont pas besoin de compte.

Le modèle d'embeddings (environ 470 Mo) est téléchargé au premier lancement s'il n'est pas déjà en cache. Pour un démarrage léger sans ce modèle, mettez `AI_ENGINE=tfidf` dans `.env`.

Les mots de passe de `.env` ne servent qu'à la création initiale des comptes. Pour repartir de zéro, arrêtez le serveur et supprimez `data/assistant.db`.

## Livrables

| Livrable | Emplacement |
|---|---|
| Base de connaissances de démonstration | `data/connaissances.json` (32 articles, 7 catégories) |
| API | `app/main.py`, contrat `docs/openapi.json` |
| Interface | `app/static/` |
| Scénarios de test | `tests/test_api.py`, `docs/tests.md` |
| Métriques de pertinence | `docs/metriques.md`, `scripts/evaluer.py` |
| Documentation | `docs/documentation.md` |
| Vidéo | `docs/demo.webm`, script de présentation `docs/script_video.md` |

## Commandes utiles

```bash
python -m pytest -q                      # tests automatisés
python -m scripts.evaluer                # recalcule les métriques
python -m scripts.demo_navigateur        # parcours complet dans le navigateur
```

Le parcours navigateur demande `pip install websocket-client` ainsi que Chrome ou Edge. Ajoutez `opencv-python pillow` et l'option `--video docs/demo.webm` pour réenregistrer la vidéo.

## Styles Tailwind

Les guides pratiques et les écrans de gestion (`app/static/guides.js`) utilisent Tailwind CSS compilé localement, sans CDN. Le fichier `app/static/tailwind.css` est déjà fourni. Après une modification des classes :

```bash
npm install
npm run build:css                        # source : styles/tailwind.css
python -m scripts.verif_guides           # vérification dans le navigateur
```

## Structure

```
app/
  main.py        routes REST, authentification, droits, traçabilité
  services.py    logique métier (incidents, assistance, tickets, statistiques)
  ia.py          classification, recherche sémantique, regroupement
  schemas.py     validation des entrées
  securite.py    mots de passe, jetons, limitation de débit, masquage
  db.py          schéma SQLite
  demo.py        chargement des données de démonstration
  static/        interface web
data/            connaissances, exemples d'entraînement, jeu d'évaluation
```
