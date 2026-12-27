# Architecture du tableau de bord

Le frontend du jour 14 fournit un espace de recherche en français, adapté aux écrans de bureau et aux mobiles. Il utilise React, TypeScript, Vite et Tailwind CSS avec les dépendances déjà verrouillées. Les valeurs affichées proviennent de l’API du jour 13.

## Démarrer

Appliquer les migrations PostgreSQL jusqu’à `head`, créer un compte local et démarrer FastAPI conformément au [guide de l’API](api-securisee.md). Pour peupler la démonstration, charger la partition d’entraînement avec `python -m app.seed --dataset ../data/generated` depuis `backend/`.

Depuis `frontend/`.

```sh
npm ci
npm run dev
```

Ouvrir `http://127.0.0.1:5173` et se connecter avec le compte local provisionné. Vite transmet `/api`, `/docs` et `/openapi.json` au backend configuré par `API_PROXY_TARGET` (par défaut `http://127.0.0.1:8000`). Le lien de documentation ouvre Swagger dans un nouvel onglet.

## Navigation et composants

| Vue | Contenu et actions |
| --- | --- |
| Tableau de bord (`#dashboard`) | Quatre compteurs, représentation des volumes, autorisation locale, état du serveur et actualisation. |
| État des services (`#services`) | Disponibilité indépendante de FastAPI et de PostgreSQL, nouvelle vérification et accès à Swagger. |
| Mon compte (`#account`) | Connexion, identité, rôle, expiration et déconnexion. |
| Patients (`#patients`) | Recherche et gestion des dossiers synthétiques. |
| Examens (`#examinations`) | Choix du patient et chronologie des examens. |
| Documents (`#documents`) | Import, traitement, aperçu et téléchargement des comptes rendus. |

La barre latérale et le header partagent les composants de navigation. Sur les petits écrans, le menu devient un dialogue modal avec retour au focus et fermeture via Échap. Les liens utilisent des fragments d’URL et permettent le retour et l’avance du navigateur. Le jour 15 rend accessibles les modules Patients, Examens et Documents. Les modules Analyses IA, Suivi RECIST et Rapports sont annoncés comme à venir. [Architecture des dossiers et documents](patients-documents.md)

Les éléments réutilisables comprennent les boutons, cartes, icônes, messages d’état, pastilles de disponibilité et formulaire de connexion. La palette utilise des variables CSS pour les surfaces, contrastes, bordures et couleurs d’accent. Le thème clair ou sombre suit initialement la préférence du système et peut être modifié dans le header. Seule cette préférence est persistée dans `localStorage`. Les médias adaptatifs réorganisent les cartes et les panneaux sans défilement horizontal aux tailles contrôlées. Les contrôles utilisent des libellés, un focus visible, des états textuels et respectent la préférence de mouvement réduit.

## Données et états

Le client appelle `GET /api/v1/stats` après connexion. Il vérifie que les quatre compteurs sont des entiers non négatifs. Les cartes représentent les patients, examens, documents et toutes les exécutions d’extraction enregistrées. Les barres comparent leurs décomptes au maximum actuel. Elles représentent les volumes de la base, sans série temporelle ni estimation clinique. L’heure affichée correspond à la dernière réponse acceptée.

| État | Présentation |
| --- | --- |
| Session absente | Valeurs indisponibles (`—`) et formulaire de connexion. Aucun appel aux statistiques protégées. |
| Chargement | Squelettes de cartes et message accessible jusqu’à la réponse. |
| Base vide | Les quatre valeurs réelles à zéro et message permettant d’actualiser. |
| Réponse valide | Compteurs et graphique mis à jour. |
| Erreur HTTP ou réseau, réponse invalide | Valeurs indisponibles et action de relance. |
| HTTP `401` ou expiration | Fermeture locale de la session et retour au formulaire. |

Le contrôle public appelle `/api/v1/health` et `/api/v1/health/ready`. Une indisponibilité PostgreSQL connue est distincte d’un état impossible à vérifier. Le bouton de vérification garde le fonctionnement du jour 01. L’actualisation du tableau de bord relance les contrôles et la récupération des statistiques protégées.

Le jeton retourné par `/api/v1/auth/login` reste en mémoire. Il est transmis dans l’en-tête `Authorization` et le délai d’expiration est appliqué dans le navigateur. Une actualisation complète de la page demande une nouvelle connexion. La déconnexion supprime immédiatement les statistiques affichées puis demande la révocation côté serveur. Une erreur de révocation est signalée. Les valeurs rejetées par le backend restent masquées dans les erreurs du formulaire.

## Vérification

Depuis `frontend/`.

```sh
npm test
npm run lint
npm run format:check
npm run build
```

Les tests natifs Node vérifient les contrats et erreurs du client HTTP sans ajouter de dépendance au frontend. La vérification navigateur utilise Playwright dans Microsoft Edge avec les services natifs et une base PostgreSQL isolée. Le détail des résultats observés figure dans le [journal du jour 14](../daily_logs/day_14.md).

Les écrans d’analyse affichent les preuves, les corrections et le suivi RECIST. La rubrique **Synthèses** regroupe les pré-comptes rendus et leurs décisions de relecture. Le prototype reste destiné à la recherche sur des données synthétiques. Une vérification complète de l’accessibilité et du déploiement reste à réaliser. [Parcours des synthèses](syntheses.md)
