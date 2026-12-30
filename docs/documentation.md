# Documentation technique

## 1. Architecture

```
Navigateur (HTML/CSS/JS)  ──HTTP/JSON──▶  API FastAPI (/api/v1)
                                            ├── Services métier ──▶ SQLite
                                            └── Moteur IA (embeddings + régression logistique + TF-IDF)
```

Un seul processus sert l'API et l'interface. Tout le traitement d'IA s'exécute localement : aucune description d'incident n'est envoyée à un service externe.

## 2. Parcours principal

1. `POST /api/v1/incidents` enregistre l'incident et renvoie la catégorie et la priorité.
2. `POST /api/v1/assistance/rechercher` avec `incident_id` renvoie jusqu'à trois procédures. Si la confiance est trop faible, un ticket est créé immédiatement.
3. L'utilisateur suit les étapes une à une.
4. `POST /api/v1/assistance/feedback` enregistre le résultat. En cas d'échec de la dernière procédure, un ticket est créé.
5. `POST /api/v1/incidents/{id}/escalader` permet à tout moment de demander un technicien.

États d'un incident : `nouveau` → `en_assistance` → `resolu` ou `escalade`.
États d'un ticket : `ouvert`, `en_cours`, `resolu`.

## 3. API

Toutes les routes du contrat indicatif sont conservées. Le détail complet se trouve sur `/docs` et dans `docs/openapi.json`.

| Méthode | Route | Accès | Rôle |
|---|---|---|---|
| POST | `/auth/invite` | public | Session utilisateur anonyme |
| POST | `/auth/connexion` | public | Connexion du support |
| GET | `/auth/moi` | connecté | Profil courant |
| POST | `/incidents` | connecté | Créer et catégoriser un incident |
| GET | `/incidents`, `/incidents/{id}` | connecté | Consulter ses incidents |
| POST | `/incidents/{id}/escalader` | connecté | Transférer au support |
| POST | `/assistance/rechercher` | connecté | Rechercher des solutions (`incident_id` ou `texte`) |
| POST | `/assistance/feedback` | connecté | Résultat, note de 1 à 5, obsolescence |
| GET | `/tickets`, `/tickets/{id}` | connecté | Suivi des tickets |
| PATCH | `/tickets/{id}` | technicien | Traiter un ticket |
| GET | `/connaissances`, `/connaissances/{id}` | public | Articles autorisés |
| POST, PATCH | `/connaissances`, `/connaissances/{id}` | technicien | Ajouter ou modifier un article |
| DELETE | `/connaissances/{id}` | admin | Désactiver un article |
| GET | `/statistiques` | technicien | Indicateurs |
| GET | `/statistiques/recurrences` | technicien | Problèmes récurrents |
| GET | `/categories` | public | Catégories actives |
| POST, PATCH | `/categories`, `/categories/{code}` | admin | Gérer les catégories |
| GET, POST, PATCH | `/comptes` | admin | Gérer les comptes |
| GET | `/journal` | admin | Journal des appels |
| GET | `/sante` | public | État du service et modèle utilisé |

L'administrateur dispose de tous les droits du technicien. `DELETE` désactive l'article sans l'effacer, afin de préserver l'historique ; `PATCH {"actif": true}` le réactive.

Format des erreurs :

```json
{"erreur": {"code": 422, "message": "Données invalides.", "details": [{"champ": "description", "message": "..."}], "requete_id": "3f2a..."}}
```

Codes utilisés : 200, 201, 401 (non authentifié), 403 (droits insuffisants), 404, 409 (conflit d'état), 413, 422 (validation), 429 (limite atteinte), 503.

## 4. Composant intelligent

### Représentation du texte
Le modèle `paraphrase-multilingual-MiniLM-L12-v2` transforme chaque texte en un vecteur de 384 dimensions. La requête concatène la description et le message d'erreur.

### Classification
Une régression logistique est entraînée sur les vecteurs de 112 exemples étiquetés (`data/entrainement.json`), complétés par le titre et le résumé des articles actifs. Une catégorie créée par l'administrateur est donc prise en compte dès qu'elle contient des articles. L'index est reconstruit automatiquement après chaque modification de la base.

### Priorité
La priorité part de la valeur par défaut de la catégorie, puis des règles explicites l'ajustent (impact collectif, incident de sécurité, urgence, gêne mineure). La raison retenue est affichée.

### Recherche
Pour chaque article actif et public :

```
brut = 0,75 × sémantique + 0,25 × lexical + 0,12 × P(catégorie) + compatibilité
confiance = borne((brut − 0,20) / 0,60, 0, 1)
```

- `sémantique` : meilleure similarité cosinus avec le titre ou avec le titre et le résumé ;
- `lexical` : similarité TF-IDF, utile pour les codes d'erreur et les sigles ;
- `P(catégorie)` : probabilité donnée par le classifieur, qui combine les deux approches ;
- `compatibilité` : −0,25 si le système ne correspond pas, −0,10 pour l'équipement.

Si le classifieur hésite (probabilité < 0,6), la catégorie de l'article trouvé l'emporte.

### Repli
Sous le seuil de 0,45 (`CONFIDENCE_THRESHOLD`), aucune procédure n'est proposée. L'assistant fournit des conseils généraux et crée un ticket. Une panne du modèle suit le même chemin avec le motif `erreur_modele`.

### Vérifiabilité
Chaque suggestion contient sa source (référence, titre, version, lien) et le détail du score. L'assistant ne génère pas de texte libre : les étapes affichées sont exactement celles de l'article.

### Moteur de secours
Si le modèle transformer ne peut pas être chargé, un moteur TF-IDF prend le relais avec ses propres paramètres.

## 5. Statistiques et récurrences

- Taux de résolution assistée = incidents résolus par l'assistant / (résolus + escaladés).
- Incidents fréquents : regroupement par article proposé en premier.
- Récurrences : les tickets de la période sont regroupés par similarité cosinus (seuil 0,62). Chaque groupe d'au moins trois tickets indique sa tendance entre les deux moitiés de la période et une recommandation.

## 6. Sécurité

| Exigence | Mise en œuvre |
|---|---|
| Authentification des techniciens | Mots de passe hachés (PBKDF2-SHA256), jetons signés HMAC-SHA256 valables 8 h |
| Contrôle d'accès | Rôles vérifiés côté serveur à chaque requête ; un utilisateur ne voit que ses demandes |
| Limitation des requêtes | Par adresse IP : 120/min au total, 30/min pour l'IA, 10/min pour la connexion |
| Protection de la configuration | Secrets dans `.env`, exclu de Git et généré aléatoirement |
| Aucun secret demandé aux utilisateurs | Session anonyme, avertissement dans le formulaire, masquage automatique des secrets saisis |
| Autres | Requêtes SQL paramétrées, échappement HTML, politique CSP, taille de requête limitée |

Traçabilité : chaque réponse porte un en-tête `X-Request-ID`. Le journal conserve la date, la route, le statut, la durée et l'acteur, sans le contenu des requêtes.

## 7. Limites

- Le jeu d'évaluation est restreint et le seuil a été réglé dessus ; les métriques sont optimistes.
- Le masquage des secrets repose sur des motifs et ne détecte pas tout.
- Le limiteur de débit est en mémoire et convient à un seul processus.
- Les jetons ne peuvent pas être révoqués individuellement avant expiration, sauf en désactivant le compte.
- L'historique initial utilisé par les statistiques est fictif (`DEMO_DATA=false` pour le désactiver).
