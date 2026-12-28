# Intégration et déploiement local

## Démarrage

Depuis la racine du dépôt, copiez `.env.example` vers `.env` et renseignez un mot de passe PostgreSQL local. Lancez `docker compose up --build --wait`, puis inspectez l’état des services avec `docker compose ps --all`.

1. PostgreSQL 18 initialise son volume et accepte les connexions.
2. Le service `migrate` utilise l’image et la configuration PostgreSQL du backend. Il applique `alembic upgrade head` et doit terminer avec le code 0.
3. FastAPI démarre après cette migration. Le contrôle de disponibilité vérifie la connexion PostgreSQL.
4. Nginx sert le build Vite en tant qu’utilisateur non privilégié. Il transmet les routes API et Swagger à FastAPI sur la même origine. Le développement natif reste disponible avec `npm run dev`.

L’interface et l’API sont publiées sur la boucle locale. PostgreSQL reste accessible sur le réseau interne de Compose. `docker compose down` conserve les données du volume.

Le corpus documentaire versionné est fourni dans l’image backend. Le contexte de build est la racine du dépôt. Pour construire cette image seule, utilisez `docker build -f backend/Dockerfile .`. Si vous chargez le jeu de démonstration complet dans Compose, montez le dossier généré sur `/data/generated` en lecture seule dans le service backend avant d’exécuter la commande de chargement. Les fichiers originaux restent alors accessibles aux aperçus et aux téléchargements. [Configuration Compose](../../docker-compose.yml) · [Migration et données de démonstration](../../README.md#database-migration-and-demo-data)

## Couverture automatisée

| Vérification | Couverture |
| --- | --- |
| Suite Python | API, PostgreSQL, migrations, gestion des fichiers, OCR français, générateur et modules d’évaluation. |
| Suite frontend | Tests Node, ESLint, Prettier et compilation TypeScript/Vite. |
| Parcours Chromium | Connexion, création du dossier et des examens, import PDF et TXT, aperçu PDF, OCR d’un scan synthétique, extraction Regex, sélection de la preuve, correction et validation, calcul RECIST, approbation et téléchargement de la synthèse PDF. |
| Contrôles d’accès et d’entrée de bout en bout | Accès anonyme refusé, autorisations de relecteur, révocation à la déconnexion, refus d’un fichier texte présenté comme PDF, correspondance des octets de la source, et export bloqué avant approbation. |

`python tests/e2e/workflow.py` démarre un projet Compose unique sur des ports locaux libres. Il génère les identifiants de test, injecte les mots de passe sur l’entrée standard du conteneur, puis supprime le volume et les conteneurs de ce projet. Par défaut, Playwright utilise son Chromium. `ONCOTRACK_E2E_BROWSER_EXECUTABLE` permet de fournir le chemin d’un Chromium local, par exemple Microsoft Edge. Sous Linux, installez les dépendances système avec `python -m playwright install --with-deps chromium`. [Prérequis et commandes](../../README.md#development-checks) · [Playwright en CI](https://playwright.dev/python/docs/ci)

Le workflow GitHub **Integration** lance ces trois vérifications sur les changements de `master`, sur les pull requests vers cette branche et à la demande. Les actions tierces sont référencées par leur SHA complet et le jeton du workflow a un accès en lecture au contenu. Le job Compose reconstruit les images et vérifie leur déploiement éphémère sur l’agent d’intégration. [Workflow](../../.github/workflows/integration.yml) · [Sécurisation des workflows GitHub](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions)

## Périmètre des contrôles

Le contrôle d’entrée couvre la taille des requêtes et des documents, le type déclaré, le nombre de pages, la taille du texte et les limites de rendu OCR. L’API protège les documents et les synthèses par session et renvoie des réponses protégées sans mise en cache. L’interface sert ses fichiers avec des en-têtes anti-interprétation de type, anti-intégration en iframe et sans référent. [API sécurisée](api-securisee.md) · [Traitement des documents](traitement-documents.md)

Le déploiement testé cible un poste local de recherche avec des données synthétiques. L’authentification reste organisée autour de deux rôles partagés. Le parcours navigateur couvre Regex et les workflows de revue sur quelques dossiers synthétiques. Les modèles d’inférence optionnels nécessitent leur environnement dédié. Les tests ne mesurent ni la performance clinique ni la résistance d’un service exposé à Internet.
