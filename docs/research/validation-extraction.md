# Validation des extractions et traçabilité

## Contrôles déterministes

Le validateur reçoit le document traité et le résultat d’une extraction selon le contrat `0.1.0`. Il utilise les modèles Pydantic stricts puis vérifie les éléments suivants. [Contrat d’extraction](contrat-extraction.md)

| Contrôle | Vérifications |
| --- | --- |
| Structure | Champs attendus, valeurs autorisées, nombres finis et positifs ou nuls, identifiants de lésion uniques. |
| Preuves | Page, bornes Unicode, égalité avec le texte normalisé, inclusion dans la mention de lésion. |
| Mesures | Unités mm et cm, conversion, rôle temporel, axe et cohérence du diamètre sélectionné. |
| Contradictions | Identité, date, présence, négation, valeurs attribuées à une autre lésion et duplications de preuves. |
| Incertitudes | Données manquantes, associations ambiguës, axes inconnus, contexte insuffisant et OCR. |
| Citations RAG | Identifiant, version du corpus, URL, repère et extrait local. |

Les contrôles de contexte réutilisent les expressions et l’analyse des mesures existantes. L’extraction et ses preuves restent disponibles dans l’enveloppe lorsque les types du résultat sont valides. Le rapport de validation décrit les anomalies avec un code, un chemin jusqu’au champ et une explication. `lesion_reviews` réunit les codes qui concernent chaque lésion.

## Utilisation

Depuis `backend/`, exécuter une extraction suivie des contrôles ou fournir le JSON d’une extraction déjà exportée. Pour un PDF, utiliser les mêmes paramètres OCR que lors de l’extraction originale. Si un identifiant de document explicite a été utilisé, le fournir également à la validation.

```sh
python -m app.extraction ../data/synthetic/examples/DOC-P051-E02.txt --validate
python -m app.extraction ../data/synthetic/examples/DOC-P051-E02.txt --validate-json path/to/extraction.json
```

`--validate` s’applique également à `--ner-model`, `--llm` et `--rag-model`. Pour le RAG, les références restent dans `knowledge_citations` au niveau de l’enveloppe.

| Statut | Signification | Code de sortie |
| --- | --- | ---: |
| `pending` | Aucun problème détecté par les contrôles. | 0 |
| `review_required` | Au moins un élément à vérifier lors de la relecture. | 0 |
| `invalid` | Une erreur de structure, de cohérence ou de provenance doit être corrigée. | 2 |

Le statut `human_review_status` reste `pending` dans les trois cas. Les erreurs de lecture ou d’exécution utilisent le code 1.

## Empreintes et audit PostgreSQL

Le rapport comporte `validator_version`, `document_sha256` (octets du document), `normalized_text_sha256` (pages, méthode de lecture et texte normalisé) et `extraction_sha256` (JSON canonique du résultat soumis). Ces empreintes facilitent l’identification d’une version lors des comparaisons et de la relecture.

Après migration de la base et configuration des variables PostgreSQL, demander la persistance de l’événement de validation.

```sh
python -m app.extraction ../data/synthetic/examples/DOC-P051-E02.txt --validate --audit-db
```

Le service écrit dans `audit_logs` avec l’action `validate_extraction` et l’identifiant de document sous forme d’empreinte. Les détails conservent les empreintes, l’issue et les décomptes de codes d’anomalie. Un retour réussi de l’écriture fournit `audit_log_id`. Les paramètres sensibles et les extraits du compte rendu restent hors des détails d’audit. [Base PostgreSQL](../architecture/base-de-donnees.md)

## Vérifications et périmètre

Sur l’exemple synthétique contrôlé, une mesure de `3,5 cm` correspond à `35 mm`. Soumettre la valeur `3,5` tout en gardant la preuve d’origine produit `measurement_mismatch`. Les contrôles ont aussi été exécutés sur les 83 résultats Regex issus du texte canonique de validation. Six donnent `pending` et 77 donnent `review_required`.

Depuis la racine, avec le corpus synthétique généré et les dépendances d’évaluation installées, reproduire ce contrôle.

```sh
python -m experiments.scripts.evaluate_validation --dataset data/generated
```

Les accords et désaccords contextuels dépendent du vocabulaire reconnu. Les situations ambiguës, les interprétations cliniques et le rapprochement longitudinal exigent une relecture. Les citations de connaissances sont comparées au corpus local versionné. L’évaluation des performances des quatre méthodes sur le jeu réservé reste à réaliser. [Journal du jour 10](../daily_logs/day_10.md)
