# Traitement local des documents

Le module `app.document_processing` lit un TXT ou un PDF et retourne le texte page par page. Pour un PDF, PyMuPDF lit la couche texte existante. Le module rend les pages sans texte exploitable à 300 DPI et les transmet en mémoire à Tesseract. Le français (`fra`) est la langue par défaut. [Documentation PyMuPDF](https://pymupdf.readthedocs.io/en/latest/classes/page/text.html) · [Documentation Tesseract](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html)

## Exécuter sur les exemples synthétiques

Installez les dépendances verrouillées du backend. Le TXT et les PDF texte sont lisibles avec les dépendances Python seules. Pour les scans sous Windows, installez Tesseract 5, ajoutez `fra.traineddata` au répertoire `tessdata`, puis vérifiez que `tesseract --list-langs` inclut `fra`. Si l’exécutable est hors du `PATH`, indiquez son chemin avec `TESSERACT_CMD`. Pour des modèles dans un répertoire distinct, définissez `TESSDATA_PREFIX` vers ce répertoire. Le Dockerfile backend installe Tesseract et le modèle français. [Installation Tesseract](https://github.com/tesseract-ocr/tessdoc/blob/main/Installation.md) · [Modèle français](https://github.com/tesseract-ocr/tessdata_fast/blob/4.1.0/fra.traineddata)

Depuis `backend/` avec le virtualenv actif.

```sh
python -m pip install --require-hashes -r requirements.txt
python -m app.document_processing ../data/synthetic/examples/DOC-P051-E02.txt
python -m app.document_processing ../data/synthetic/examples/DOC-P014-E02.pdf
python -m app.document_processing ../data/synthetic/examples/DOC-P006-E02.pdf
```

`--ocr-language fra+eng` active deux langues si les deux modèles sont disponibles. `--force-ocr` permet de relire les pages d’un PDF lorsqu’une couche texte partielle ou incorrecte a été détectée lors de la relecture. Le module retourne le JSON sur la sortie standard. L’API du jour 13 réutilise le traitement par défaut et stocke la source et les pages normalisées dans PostgreSQL. Le jour 15 ajoute l’import depuis l’interface et l’aperçu visuel PNG des pages PDF. [Import HTTP](api-securisee.md#import-et-chaîne-danalyse) · [Dossiers et documents](patients-documents.md)

## Coordonnées et normalisation

- `format` indique TXT ou PDF. `sha256` correspond aux octets du document source.
- Chaque élément de `pages` donne `page` (à partir de 1 pour un PDF, `null` pour un TXT) et `source` (`txt`, `pdf_text`, `ocr` ou `empty` pour une page PDF sans contenu visible détecté).
- `raw_text` conserve le texte décodé ou extrait. `text` est la version normalisée en Unicode NFC et fins de ligne LF. Les espaces sont uniformisés dans chaque ligne, une ligne vide sépare des blocs, et une page non vide se termine par un LF. Les virgules décimales, unités, symboles et mots issus de la lecture restent dans le texte.
- Chaque élément de `lines` fournit `start` et `end` dans le texte normalisé, ainsi que `raw_start` et `raw_end` dans le texte brut de cette même page. Les bornes partent de zéro et comptent les points de code Unicode, avec fin exclue. Les bornes brutes couvrent la ligne d’origine, hors fin de ligne.
- `ProcessedPage.evidence(start, end)` retourne `{page, start, end, text}` conformément au contrat du projet. Une preuve est calculée sur la version effectivement lue. Les positions des annotations du corpus s’appliquent à son texte de référence. [Contrat d’extraction](../research/contrat-extraction.md)

## Entrées et limites

Le module accepte les TXT UTF-8 avec ou sans BOM et les TXT UTF-16 avec BOM. Il vérifie l’extension et la signature PDF, refuse les PDF qui exigent un mot de passe et limite le fichier à 20 Mio, le PDF à 100 pages, le texte brut cumulé à un million de caractères et le rendu OCR à 16 millions de pixels par page. L’appel Tesseract est limité à 30 secondes par page. Une erreur signale la page lorsque le traitement a commencé.

En mode automatique, une couche texte contenant des caractères alphanumériques est prioritaire. Une page associant du texte sélectionnable et du texte dans une image peut donc nécessiter `--force-ocr`. La mise en page complexe, les scans difficiles et la qualité clinique des transcriptions restent à évaluer. Les positions sont textuelles et par ligne.
