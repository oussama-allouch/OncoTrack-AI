# Architecture du prototype

```mermaid
flowchart LR
    U[Interface React et TypeScript] --> W[Nginx ou Vite en développement]
    W --> A[FastAPI /api/v1]
    A --> S[Services et validation]
    S --> D[Couche SQLAlchemy]
    D --> P[(PostgreSQL)]
    S --> X[PyMuPDF et Tesseract]
    S --> N[Regex ou spaCy]
    S --> L[Serveur LLM local optionnel]
    S --> R[Potion et index FAISS optionnels]
```

L’application utilise une session bearer révocable en mémoire côté navigateur. Les routes contrôlent le rôle, les services appliquent les règles et la couche de données conserve les relations et l’historique. Compose initialise PostgreSQL, applique Alembic puis expose l’API et l’interface sur la boucle locale.

```mermaid
flowchart TD
    I[Rapport TXT ou PDF] --> T[Texte normalisé par page]
    T --> E[Extraction des mentions et mesures]
    K[Passages documentaires optionnels] -.-> E
    E --> V[Schéma et preuves textuelles]
    V --> H[Correction et validation humaines]
    H --> F[Association longitudinale proposée]
    F --> C[Correspondances confirmées et calcul des cibles]
    C --> P[Synthèse sourcée et approbation]
    P --> O[Export PDF]
```

Le système garde séparés le texte source, les propositions d’extraction, les versions de relecture et le résultat du calcul. Une mesure ou association manquante demeure explicite. Le calcul est déterministe et indépendant de l’extracteur.

[Modèle de données](architecture/base-de-donnees.md) · [API](architecture/api-securisee.md) · [Documents](architecture/traitement-documents.md) · [Relecture et suivi](architecture/analyse-longitudinale.md) · [Synthèses](architecture/syntheses.md)
