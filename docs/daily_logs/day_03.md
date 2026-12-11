# Jour 03 — Corpus synthétique

**Date** 11 décembre 2026

## Objectifs

Produire un corpus francophone reproductible de patients, examens et lésions fictifs, annoter les comptes rendus et préparer des partitions disjointes et des exemples dans les formats prévus.

## Travail réalisé

- Vérifié l’état Git et la présence de `20b35b8` sur `origin/master`, puis relu le contrat d’extraction du jour 02, la feuille de route et les journaux précédents.
- Généré avec la graine `20261211` les 100 patients, 405 examens, 210 lésions et 405 rapports annotés. Les sorties comprennent 242 TXT, 122 PDF texte et 41 PDF scannés sans couche texte.
- Créé les partitions de 60, 20 et 20 patients, avec deux gabarits spécifiques au test. Les annotations comprennent les observations structurées du jour 02, les entités NER, les preuves textuelles, les mentions niées et les liens longitudinaux de référence.
- Documenté la reproduction du corpus et ajouté trois exemples annotés issus de la partition d’entraînement. [Fiche du corpus](../../data/DATASET_CARD.md) · [Exemples](../../data/synthetic/examples/README.md)

## Fichiers modifiés

- `data/synthetic/` pour le générateur, le verrou de dépendances, les tests et les exemples.
- `.gitattributes`, `.gitignore`, `data/DATASET_CARD.md`, `README.md`, `PROGRESS.md`, `CHANGELOG.md` et ce journal.

## Vérifications exécutées

| Commande ou contrôle | Résultat observé |
| --- | --- |
| `python -m pip install --require-hashes -r data/synthetic/requirements.txt` et `python -m pip check` | Réussis avec Python 3.13.11. |
| `python -m data.synthetic.generate --seed 20261211` | Réussi. Le manifeste local contient les décomptes figurant dans la fiche. |
| `python -m unittest discover -s data/synthetic/tests -v` | 6 tests réussis. Schéma, preuves, relations, formats, partitions et scénarios contrôlés. Les empreintes SHA-256 de tous les fichiers concordent entre deux générations dans le même environnement. |
| `python -m pytest -c backend/pyproject.toml` | 3 tests de santé réussis. |
| Ruff sur le corpus et le backend. `npm run lint`, `npm run format:check`, `npm run build` côté frontend. | Contrôles et build réussis. |
| Contrôle du manifeste et des liens locaux | Les décomptes de la fiche concordent avec les fichiers générés et les trois exemples sont issus de l’entraînement. Les liens locaux ont été vérifiés. |
| `docker compose config --quiet` | Réussi. Le démarrage des conteneurs reste à vérifier sur un hôte capable d’exécuter le moteur Linux. |

La relecture documentaire a comparé neuf examens et leurs annotations dans les trois partitions et les cinq contextes. Elle a couvert les unités mixtes, la disparition, la lésion nouvelle, la négation, l’incertitude, la mesure absente, les localisations identiques, la diminution ganglionnaire et la stabilité mammaire. Le PDF scanné d’entraînement a aussi été inspecté visuellement. Les preuves y distinguent notamment les valeurs simultanément exprimées en mm et en cm, ainsi que le petit axe de la nouvelle lésion ganglionnaire.

## Limites restantes

Les scans sont simulés et le vocabulaire reflète les gabarits. La qualité d’un OCR, la performance de modèles et l’usage clinique restent hors des résultats de ce jalon. La base de données et les migrations relèvent du jour 04.

## Référence Git

Consulter le hash du commit du jour 03 avec `git log -1 --format=%H -- docs/daily_logs/day_03.md`.
