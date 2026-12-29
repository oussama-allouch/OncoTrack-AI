# Démonstration sur données synthétiques

## Rejouer le parcours vérifié

Depuis la racine avec Python 3.12 et un moteur Docker Linux :

```sh
python -m pip install --require-hashes -r backend/requirements.txt -r tests/e2e/requirements.txt
python -m playwright install chromium
python tests/e2e/workflow.py
```

Le lanceur construit une pile isolée, provisionne des comptes temporaires, teste l’interface et supprime son volume. Sur un hôte Linux sans bibliothèques navigateur, utiliser `python -m playwright install --with-deps chromium`. Pour sauvegarder les captures, définir `ONCOTRACK_E2E_SCREENSHOTS` vers un dossier de sortie. [Scénario exécutable](../tests/e2e/workflow.py)

## Parcours manuel

1. [Démarrer Compose et créer un compte](installation_guide.md). Ouvrir le tableau de bord sur `http://127.0.0.1:5173` et se connecter.
2. Créer le dossier fictif `P001`. Enregistrer deux TDM, le 12 janvier et le 12 mars 2024, avec une coupe de 3 mm. Marquer la première comme référence.
3. Créer deux fichiers TXT UTF-8 avec le modèle ci-dessous. Pour le second, remplacer la date par `12/03/2024` et la ligne de mesure par `Actuellement : 13 mm (grand axe), contre 20 mm (grand axe).` Importer chaque TXT dans l’examen correspondant.

```text
DOCUMENT FICTIF - DONNÉES SYNTHÉTIQUES
TDM de surveillance
Patient P001 - examen du 12/01/2024

Résultat : nodule pulmonaire, siège lobe supérieur droit [repère R1].
Actuellement : 20 mm (grand axe).

Aucune nouvelle lésion identifiée.
```

4. Pour chaque document, ouvrir l’analyse, lancer Regex, ouvrir la preuve de la mesure et relire la sortie. Saisir un motif et confirmer la relecture avant de sauvegarder la version validée.
5. Dans **Suivi RECIST**, choisir les versions des deux dates, afficher le suivi, sélectionner la cible et confirmer les correspondances et la comparabilité. Le calcul de démonstration donne `PR` pour les cibles, de 20 à 13 mm. Consulter l’historique et le graphique.
6. Créer le pré-compte rendu, consulter les deux sources, motiver l’approbation et télécharger le PDF.
7. Pour montrer l’OCR séparément, créer un autre dossier fictif ou un examen hors de l’intervalle de suivi, puis importer le [PDF scanné synthétique](../data/synthetic/examples/DOC-P006-E02.pdf). Le résultat est un aperçu de page de rapport. La segmentation et la lecture de séries DICOM ou de volumes CT sont hors périmètre.

## Script vidéo de deux minutes

| Temps | Narration et action |
| --- | --- |
| 0:00–0:20 | Présenter le besoin de relier une valeur à son compte rendu. Montrer le tableau de bord et le caractère synthétique du dossier. |
| 0:20–0:45 | Ouvrir le dossier et les dates, puis montrer l’aperçu du PDF et le document normalisé. |
| 0:45–1:15 | Lancer Regex, cliquer sur une mesure et montrer le passage surligné. Motiver la relecture et valider. |
| 1:15–1:40 | Afficher la trajectoire de 20 à 13 mm et expliquer le calcul limité aux cibles. |
| 1:40–2:00 | Ouvrir la synthèse, approuver et montrer le PDF et les sources. Conclure sur la faible couverture des mesures dans le jeu réservé. |
