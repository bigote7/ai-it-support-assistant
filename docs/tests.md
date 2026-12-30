# Scénarios de test

Exécution : `python -m pytest -v`. Chaque test utilise une base SQLite temporaire.

| Exigence du sujet | Tests | Résultat attendu |
|---|---|---|
| Incidents de plusieurs catégories | `test_categorisation_et_recherche` (7 cas), `test_priorite_indicative` | Catégorie, priorité et article corrects |
| Recherche avec solution connue | `test_suggestion_cite_sa_source`, `test_message_erreur_pris_en_compte`, `test_compatibilite_systeme` | Suggestions sourcées, message d'erreur et système pris en compte |
| Recherche sans solution | `test_recherche_libre_sans_solution` | Réponse de repli sans suggestion |
| Parcours résolu | `test_parcours_resolu` | Incident résolu, aucun ticket, statistiques à jour |
| Parcours escaladé | `test_escalade_apres_echec_des_suggestions`, `test_escalade_confiance_faible`, `test_escalade_manuelle`, `test_feedback_article_non_propose` | Ticket créé avec le bon motif, traité puis suivi |
| Article désactivé ou modifié | `test_article_desactive`, `test_article_modifie`, `test_nouvel_article_et_nouvelle_categorie` | Changements immédiatement visibles dans la recherche |
| Droits | `test_droits_anonyme_et_utilisateur`, `test_isolation_entre_utilisateurs`, `test_droits_technicien`, `test_gestion_des_comptes` | 401, 403 ou 404 selon le cas |
| Textes vides | `test_textes_invalides`, `test_recherche_sans_parametre` | Erreur 422 |
| Erreurs du modèle | `test_erreur_modele`, `test_exception_interne_du_modele` | Repli et escalade, 503 pour les récurrences |
| Compléments | `test_masquage_des_secrets`, `test_limitation_de_debit`, `test_tracabilite`, `test_recurrences`, `test_moteur_tfidf_de_secours`, `test_qualite_minimale` | Sécurité, traçabilité et qualité minimale |

## Scénarios manuels dans l'interface

1. Valider le formulaire vide : un message d'erreur s'affiche.
2. Choisir l'exemple « Wi-Fi », avancer d'une étape, cliquer sur « Résolu » et noter : l'incident est clos.
3. Choisir « Imprimante », répondre « Toujours en panne » jusqu'au bout : un ticket est créé.
4. Choisir « Cas inconnu » : repli et ticket automatique.
5. Se connecter en technicien, résoudre le ticket : la réponse apparaît dans « Mes tickets » après déconnexion.
6. En administrateur, désactiver KB-001 : il disparaît de la base publique et des suggestions.

Ces parcours sont automatisés dans `scripts/demo_navigateur.py`.
