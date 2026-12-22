# Jour 14 — Design frontend

**Date** 22 décembre 2026

## Travail réalisé

- Relu les instructions, le plan, la progression et les journaux précédents. Vérifié le dépôt propre au commit `f59c15a`, synchronisé avec GitHub, et les livrables des jours 01 à 13.
- Construit un tableau de bord React et TypeScript en français. Ajouté la barre latérale, le header, les vues de disponibilité et de compte, et le menu mobile modal. Les modules des prochaines étapes sont indiqués dans la navigation.
- Ajouté les composants réutilisables, la palette de couleurs, les thèmes clair et sombre persistés, les contrôles accessibles au clavier, et les mises en page adaptatives.
- Connecté le tableau de bord aux quatre compteurs réels de `/api/v1/stats`, avec affichage des volumes, actualisation, états de chargement, d'erreur, de base vide et de session absente. Conservé les contrôles de disponibilité et la relance du jour 01.
- Intégré la connexion et la déconnexion locales avec le rôle retourné par l'API, l'expiration et les réponses `401`. Le jeton reste en mémoire et les valeurs protégées disparaissent à la fermeture de session. Le proxy Vite expose aussi Swagger et le schéma OpenAPI.
- Ajouté les tests du client HTTP avec le module natif Node, sans dépendance supplémentaire au frontend. Documenté l'architecture dans le [guide du tableau de bord](../architecture/frontend-dashboard.md).

## Vérifications exécutées

| Commande ou contrôle | Résultat observé |
| --- | --- |
| `npm test` depuis `frontend/` | 7 tests réussis. Contrôles des compteurs, réponses invalides, sessions, échecs de révocation et distinction API/PostgreSQL. |
| `npm run lint`, `npm run format:check`, `npm run build` | Réussis. Compilation TypeScript et build Vite de production réalisés avec le verrou npm existant. |
| `python -m pytest -c backend/pyproject.toml backend/tests data/synthetic/tests experiments/tests` | 198 tests réussis en 98,94 secondes avec PostgreSQL 18 isolé et Tesseract français. |
| Microsoft Edge, Playwright 1.56.0, Vite/Uvicorn/PostgreSQL réels | Le formulaire rejette les identifiants invalides, puis affiche les quatre valeurs zéro de la base vide. Après import réel du corpus d'entraînement et lancement d'une extraction Regex, les compteurs affichent 60 patients, 246 examens, 246 documents et une extraction, identiques à `/api/v1/stats`. |
| Navigation, thèmes et responsive | Contrôles à 320, 390, 768, 1024 et 1440 pixels sans défilement horizontal. Les vues, le retour navigateur, le menu mobile avec Échap, le changement de thème et sa persistance fonctionnent. Swagger et OpenAPI sont accessibles via le proxy. |
| États, sécurité et récupération | État de chargement vérifié avec délai réseau simulé. Un arrêt réel de l'API provoque l'état d'erreur, puis les statistiques reviennent au redémarrage. Un échec de readiness PostgreSQL simulé distingue la base de l'API. La déconnexion révoque réellement le jeton, le rôle réviseur s'affiche et une révocation côté serveur fait revenir au formulaire. Aucune erreur JavaScript de page lors du contrôle final. |

Le premier contrôle navigateur a confirmé les assertions mais produit une exception d'annulation lors de la fermeture du banc d'essai Playwright. La simulation du délai a été corrigée et la suite navigateur a été rejouée avec succès sur une nouvelle base isolée. Les captures des interfaces clair, sombre, mobile, de connexion, de base vide et d'erreur ont été inspectées localement. Les captures, les installations de test et les bases temporaires sont dans l'environnement local ignoré.

La revue des 17 fichiers préparés et le contrôle du diff Git ont confirmé le périmètre du jour 14. Aucun motif de secret contrôlé ni artefact de test n'a été relevé dans les fichiers préparés.

## Limites restantes

Les statistiques représentent les totaux actuels de la base. Les écrans de gestion des patients et documents, les visualisations et corrections cliniques constituent les prochains jalons. Les comptes de recherche sont provisionnés via le backend. Un audit complet d'accessibilité et la vérification du déploiement conteneurisé restent à faire.

## Référence Git

`git log -1 --format=%H -- docs/daily_logs/day_14.md` retrouve le commit `feat: build responsive frontend dashboard`.
