# Métriques de pertinence

Jeu d'évaluation : `data/evaluation.json`, soit 42 incidents avec une solution attendue et 16 demandes sans solution. Ces phrases sont distinctes des exemples d'entraînement. Seuil de confiance : 0.45.

Commande : `python -m scripts.evaluer --moteur tous`

| Métrique | transformer | tfidf |
|---|---|---|
| Exactitude de la classification | 0.952 | 0.881 |
| F1 macro de la classification | 0.952 | 0.924 |
| Hit@1 (bon article en 1re position) | 0.952 | 0.881 |
| Hit@3 (bon article parmi les suggestions) | 0.952 | 0.881 |
| MRR (rang réciproque moyen) | 0.952 | 0.881 |
| Couverture (cas connus recevant une suggestion) | 0.952 | 0.905 |
| Repli correct (cas sans solution escaladés) | 1.0 | 0.875 |
| Latence moyenne (ms) | 21.9 | 2.4 |
| Latence p95 (ms) | 27.9 | 3.1 |

Un cas connu envoyé en repli compte comme un échec pour Hit@1, Hit@3 et MRR.

Limite : le jeu est petit et rédigé à la main, et le seuil de confiance a été réglé en l'observant. Ces chiffres sont donc optimistes par rapport à de vrais tickets.

## Erreurs du moteur `transformer` (sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)

| Requête | Attendu | Obtenu | Confiance |
|---|---|---|---|
| Le copieur signale un bourrage dans le bac 2 | impression/KB-008 | materiel/repli | 0.369 |
| Excel se bloque et plante régulièrement | logiciel/KB-019 | logiciel/repli | 0.41 |
| Mon ordinateur portable est branché mais la batterie reste à 5 % | materiel/KB-026 | systeme/KB-026 | 0.813 |

## Erreurs du moteur `tfidf` (tfidf-mots-caracteres)

| Requête | Attendu | Obtenu | Confiance |
|---|---|---|---|
| L'ordinateur ne trouve plus l'imprimante | impression/KB-006 | materiel/KB-025,KB-008,KB-014 | 0.649 |
| Il ne reste presque plus de place sur mon disque | systeme/KB-017 | indeterminee/repli | 0.392 |
| Excel se bloque et plante régulièrement | logiciel/KB-019 | indeterminee/repli | 0.365 |
| Je n'entends rien dans mes écouteurs | materiel/KB-025 | indeterminee/repli | 0.24 |
| Un faux message de ma banque me demande de confirmer mes codes | acces/KB-028 | indeterminee/repli | 0.269 |
| Quelle est la recette de la tarte aux pommes ? | repli | KB-012 | 0.486 |
| Le badge d'entrée du parking ne fonctionne plus | repli | KB-024 | 0.64 |
