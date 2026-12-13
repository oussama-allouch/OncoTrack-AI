# Jour 05 — Traitement des documents

**Date** 13 décembre 2026

## Objectifs

Lire les rapports TXT et PDF, reconnaître le texte des pages scannées et produire un texte normalisé avec des positions de preuve vérifiables.

## Travail réalisé

- Vérifié l’état initial et le commit `ed8b6a4` sur `origin/master`. Relu les instructions et les journaux des jours 01 à 04, ainsi que le contrat des preuves et les exemples annotés.
- Ajouté la lecture locale du TXT, l’extraction PyMuPDF et l’OCR par page avec Tesseract. La sortie conserve le texte brut, le texte normalisé, les coordonnées textuelles et l’empreinte du fichier.
- Ajouté un point d’entrée CLI, la validation des entrées et des limites de ressource. Le Dockerfile installe Tesseract et le modèle français. La configuration native permet de choisir l’exécutable et le répertoire des modèles.
- Comparé les sorties des 246 rapports de la partition d’entraînement avec le texte de référence. Les 147 TXT et les 74 PDF texte concordent exactement. Les 25 PDF scannés produisent du texte et trois transcriptions normalisées concordent exactement. Cette comparaison vérifie le fonctionnement sur le corpus d’entraînement. [Traitement et coordonnées](../architecture/traitement-documents.md)

## Fichiers modifiés

- `backend/app/document_processing/`, `backend/tests/test_document_processing.py`, dépendances backend et `backend/Dockerfile`.
- `README.md`, `PROGRESS.md`, `CHANGELOG.md`, `docs/architecture/traitement-documents.md` et ce journal.

## Vérifications exécutées

| Commande ou contrôle | Résultat observé |
| --- | --- |
| `python -m pip install --require-hashes -r requirements.txt -r requirements-dev.txt` et `python -m pip check` | Réussis sous Python 3.13.11 avec PyMuPDF 2.2. |
| `tesseract --list-langs` et `python -m app.document_processing` sur l’exemple scanné | Tesseract 5.5.0 avec le modèle français `tessdata_fast` 4.1.0. La sortie JSON contient la page OCR et la mesure `1,1 cm`. |
| `python -m pytest -c backend/pyproject.toml backend/tests data/synthetic/tests` | 32 tests réussis sur PostgreSQL 18.1 isolé et avec OCR français. Les tests couvrent notamment un PDF mixte, les preuves, la normalisation, les entrées invalides et le délai OCR. |
| Lecture complète de la partition d’entraînement | 246 résultats non vides avec le mode de lecture attendu, dont 25 résultats OCR. |
| Contrôle de la CLI et du README | Les trois exemples produisent un JSON lisible, un PDF corrompu retourne une erreur sur la sortie d’erreur, et les liens locaux sont valides. |
| Ruff, ESLint, Prettier et build Vite | Réussis. |
| `docker compose config --quiet` | Réussi. Le moteur Linux de Docker Desktop est indisponible sur cet hôte. |

## Limites restantes

La lecture automatique privilégie le texte existant. Un PDF combinant texte sélectionnable et image sur une même page peut nécessiter un OCR forcé. Les scans de démonstration montrent des écarts de transcription ou de mise en page, et les preuves OCR restent liées au texte reconnu. Le démarrage du conteneur backend reste à vérifier avec un moteur Docker Linux fonctionnel.

## Référence Git

Consulter le hash du commit du jour 05 avec `git log -1 --format=%H -- docs/daily_logs/day_05.md`.
