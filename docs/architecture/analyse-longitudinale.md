# Architecture prévue pour l’analyse longitudinale

Cette architecture décrit le flux prévu. Le socle déployable fournit les routes de santé, l’interface de vérification et la connexion à PostgreSQL. Le jour 13 relie les services de traitement, d’extraction, de validation, de suivi et de calcul RECIST à des routes authentifiées. Le jour 14 ajoute un tableau de bord responsive connecté aux statistiques et aux contrôles de disponibilité. Le jour 15 ajoute les dossiers patients, la chronologie des examens, l’import et l’aperçu des documents. [Contrat HTTP et sécurité locale](api-securisee.md) · [Architecture du tableau de bord](frontend-dashboard.md) · [Gestion des dossiers et documents](patients-documents.md)

```mermaid
flowchart LR
    A[Compte rendu PDF ou TXT] --> B[Lecture, OCR et texte indexé]
    B --> C[Extraction selon la méthode choisie]
    K[Références publiques] -->|RAG| C
    C --> D[Schéma commun et contrôle des preuves]
    D --> E[Relecture et corrections]
    E --> F[Suivi longitudinal]
    F --> G[Règles expérimentales RECIST]
    G --> H[Synthèse avec preuves et statut de validation]
    E --> H
```

| Responsabilité | Emplacement prévu |
| --- | --- |
| Import, affichage des preuves, correction et validation | Client React et API FastAPI sous `/api/v1`. |
| Normalisation, extraction, validation, suivi, règles et synthèse | Services Python distincts dans le même backend, avec un contrat JSON commun aux quatre méthodes d’extraction. |
| Persistance et audit | PostgreSQL avec migrations Alembic. Conserver le document et la version du texte, les sorties brutes et contrôlées, les corrections et la provenance de chaque calcul. |
| Recherche documentaire | Index FAISS de références publiques avec identifiants de passages et versions. Les citations documentaires expliquent la terminologie et les règles. L’origine d’une mesure reste le compte rendu. |
| Expérimentation | Exécutions hors interface à partir des mêmes entrées et annotations figées. Conserver la configuration, les prédictions et les métriques pour reproduire les comparaisons. |

L’OCR et la normalisation restent indépendants de l’extraction afin de comparer les méthodes sur le même texte. Le document importé est une donnée non fiable. Les consignes qu’il contient restent sans effet sur les autorisations, les appels d’outils et les règles de validation. Les associations ambiguës et les valeurs sans preuve sont soumises à relecture. Le moteur RECIST reçoit des mesures et des correspondances validées. Il conserve les valeurs de référence, les seuils appliqués et les motifs de chaque résultat expérimental. Une synthèse peut citer ces résultats et leur provenance.
