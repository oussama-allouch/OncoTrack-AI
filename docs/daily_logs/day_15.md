# Jour 15 — Patients et documents

**Date** 23 décembre 2026

## Travail réalisé

- Relu les instructions, le plan, la progression et les journaux précédents. Vérifié les livrables des jours 01 à 14 et le dépôt propre au commit `48677fe`, synchronisé avec GitHub.
- Activé les trois rubriques Patients, Examens et Documents. Ajouté la recherche par code ou contexte, les listes paginées, la création de patients synthétiques, l’édition du contexte et la chronologie des examens. Les formulaires administrateur communiquent avec l’API et affichent les conflits de données.
- Connecté le sélecteur de fichiers et le glisser-déposer à l’import binaire PDF/TXT. Affiché la progression réelle du transfert, l’attente pendant le traitement synchrone et les états enregistrés. Permis également le traitement des sources du corpus en attente.
- Ajouté la consultation du texte normalisé et le rendu authentifié des pages PDF en PNG de dimensions bornées, à partir des sources vérifiées par taille et SHA-256. Le téléchargement restitue les octets originaux. Les liens conservent les identifiants des dossiers, examens et documents, dont l’appartenance est contrôlée.
- Conservé les droits des deux rôles, les sessions locales, les thèmes et les composants du tableau de bord. L’administrateur crée et modifie les dossiers et crée les examens. Les deux rôles consultent et importent des documents. Les modèles et dépendances existants suffisent et la migration `0002` reste applicable.
- Documenté le parcours dans le [guide des dossiers et documents](../architecture/patients-documents.md) et ajouté les tests des contrats HTTP et du client frontend.

## Vérifications exécutées

| Commande ou contrôle | Résultat observé |
| --- | --- |
| `python -m pytest -c backend/pyproject.toml backend/tests data/synthetic/tests experiments/tests` | 200 tests réussis en 100,11 secondes avec PostgreSQL 18 isolé et Tesseract français, dont deux nouveaux tests concernant la recherche et les aperçus PDF. |
| `npm test` depuis `frontend/` | 15 tests réussis, dont huit nouveaux tests pour les routes, la pagination, les formulaires, la validation des fichiers, les aperçus et le transfert avec annulation. |
| `npm run lint`, `npm run format:check`, `npm run build` | Réussis. Compilation TypeScript et build Vite avec le verrou npm existant. |
| Ruff (analyse et format) | Réussi pour le backend. |
| `python -m alembic current` et `python -m alembic check` | Révision `0002 (head)` sur la base de vérification et aucune nouvelle opération de migration détectée. |
| Schéma OpenAPI | 21 chemins et 26 opérations disponibles. |
| Microsoft Edge, Playwright 1.56.0, Vite/Uvicorn/PostgreSQL réels | Création et mise à jour d’un patient, deux examens chronologiques, épaisseur de coupe absente et conflit lors d’un second examen de référence vérifiés. |
| Import et aperçu | Rejet d’une extension invalide et d’un faux PDF. Import d’un PDF numérique de deux pages, contrôle du texte de la deuxième page et téléchargement identique aux octets initiaux. Import du PDF scanné `DOC-P006-E02.pdf` avec OCR français réel, vérification de la phase de traitement, puis import et aperçu TXT. |
| Corpus, droits et navigation | Chargement du corpus de 60 patients, 246 examens et 246 documents. Recherche et pagination des dossiers, traitement de `DOC-P051-E02.txt`, refus d’un lien avec des identifiants incompatibles, consultation et import avec le rôle réviseur, absence des actions administrateur pour ce rôle. Après les opérations de test, le tableau de bord affiche 61 patients, 248 examens, 250 documents et zéro extraction. Révocation côté serveur et retour à la connexion vérifiés. |
| Thèmes et adaptation | Aperçu contrôlé à 320, 390, 768, 1024 et 1440 pixels, thème sombre et navigation mobile vérifiés. Captures inspectées localement. Aucune erreur JavaScript de page dans le parcours final. |

Le premier parcours navigateur a révélé une réponse `503` lors de deux demandes d’aperçu rapprochées. Le verrou existant de PyMuPDF accepte désormais une attente bornée de trois secondes pour un aperçu. Le test backend vérifie l’attente pendant un rendu concurrent. Le parcours complet a été rejoué avec succès sur une nouvelle base isolée. Le premier contrôle ESLint a signalé une affectation dans le banc de test XHR, corrigée avant la vérification finale.

Les installations, captures, fichiers temporaires et bases de vérification restent dans l’environnement local ignoré par Git. La revue du diff préparé et le contrôle des 23 fichiers préparés n’ont relevé aucun motif de secret contrôlé, mot de passe de la base locale ou artefact binaire/généré.

## Limites restantes

La progression du traitement OCR côté serveur reste indéterminée après la fin du transfert. Une annulation de l’attente dans le navigateur peut laisser le serveur achever l’import. Les totaux du tableau de bord reflètent la base utilisée. Les écrans d’analyse IA, les visualisations des lésions et les corrections cliniques relèvent des prochains jours. Le prototype utilise des données synthétiques et nécessite une relecture humaine. Un audit d’accessibilité et la validation du déploiement conteneurisé restent à faire.

## Référence Git

`git log -1 --format=%H -- docs/daily_logs/day_15.md` retrouve le commit `feat: implement patient and document interfaces`.
