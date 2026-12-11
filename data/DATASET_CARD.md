# Fiche du corpus synthétique OncoTrack AI

**Version** `0.1.0` · **Langue** français · **Graine de référence** `20261211`

Ce corpus de recherche contient exclusivement des patients, examens et comptes rendus fictifs. Le générateur utilise des gabarits rédigés pour le projet et des règles de simulation. Il n’utilise ni dossiers médicaux ni données personnelles. Chaque compte rendu porte la mention « DOCUMENT FICTIF - DONNÉES SYNTHÉTIQUES ».

## Composition observée

Le corpus de référence contient **100 patients**, **405 examens et comptes rendus**, et **210 lésions distinctes**. Chaque patient a 3 à 5 examens avec des identifiants et des dates simulés. Les cinq contextes comprennent chacun 20 patients. Ils couvrent le cancer pulmonaire, le cancer du sein, les lésions hépatiques, le cancer colorectal et l’atteinte ganglionnaire.

| Partition | Patients | Examens | TXT | PDF texte | PDF scannés |
| --- | ---: | ---: | ---: | ---: | ---: |
| Entraînement | 60 | 246 | 147 | 74 | 25 |
| Validation | 20 | 83 | 50 | 25 | 8 |
| Test | 20 | 76 | 45 | 23 | 8 |
| Total | 100 | 405 | 242 | 122 | 41 |

Les partitions sont disjointes par patient et stratifiées par contexte (12, 4 et 4 patients par contexte). Chaque partition comprend les dix scénarios simulés. Le test réserve deux gabarits qui placent la mesure historique avant la mesure courante. Les partitions d’entraînement et de validation utilisent trois autres gabarits. Les noms anatomiques, unités et types de lésion sont partagés. Le contrôle de fuite vérifie aussi l’absence de rapports entiers communs entre développement et test après masquage des chiffres.

Les scénarios couvrent la diminution, la stabilité, l’augmentation, l’apparition et la disparition, les mesures manquantes, les constatations douteuses, les lésions de même localisation, les unités mélangées et les formulations niées. Les mesures historiques sont présentes dans les visites comparatives. Les PDF texte et les PDF scannés ont une page. Un PDF scanné contient une image à laquelle sont appliqués une légère rotation, du flou et une compression JPEG déterministes.

## Reproduction

Depuis la racine du dépôt, dans un environnement Python 3.12 ou 3.13.

```sh
python -m pip install --require-hashes -r data/synthetic/requirements.txt
python -m data.synthetic.generate --seed 20261211
python -m unittest discover -s data/synthetic/tests -v
```

La génération écrit dans `data/generated/`. Pour comparer deux sorties, indiquer un nouveau dossier avec `--output chemin`. La commande refuse un dossier déjà présent. Le corpus complet est généré localement. Git contient le générateur, son verrou de dépendances et trois [exemples annotés issus de l’entraînement](synthetic/examples/).

| Chemin sous `data/generated/` | Contenu |
| --- | --- |
| `manifest.json` | Version, graine et décomptes par partition et format. |
| `synthetic/patients.jsonl` | Identifiants fictifs, contexte et scénario. |
| `synthetic/examinations.jsonl` | Examens, dates, modalité TDM, épaisseur simulée, référence initiale et identifiant du document. |
| `synthetic/lesions.jsonl` | Identifiants longitudinaux, localisations et examen de première mention. |
| `synthetic/reports/` | Un document TXT, PDF texte ou PDF scanné par examen. |
| `annotations/reports.jsonl` | Texte de référence, extraction structurée, entités NER, mentions niées, correspondances longitudinales et métadonnées du document. |
| `splits/{train,validation,test}.json` | Patients, nombre d’examens et identifiants des gabarits observés par partition. |

## Annotations et usage prévu

Le champ `extraction` respecte le [contrat du jour 02](../docs/research/contrat-extraction.md). Les bornes `start` et `end` indexent le texte de référence UTF-8 décodé en points de code Unicode, avec `end` exclu. `page` vaut `null` pour un TXT et `1` pour un PDF. Le texte d’un PDF scanné est la transcription connue avant rasterisation. Les lésions décrites comme disparues ou incertaines gardent une mesure courante `null`. La négation générique n’ajoute pas de lésion structurée.

Le champ `lesion_links` relie un identifiant local à celui de la lésion fictive au fil des examens. Les liens, le scénario, la partition et les autres métadonnées de génération servent de vérité terrain. Lors d’une évaluation, fournir aux extracteurs le document ou le texte de référence selon le protocole, garder les annotations à part et figer les méthodes avant d’examiner les cas de test. Les désignations de cible dans le texte sont des assertions simulées soumises à validation.

## Vérifications et limites

Les tests contrôlent les relations longitudinales, le schéma d’extraction, les extraits de preuve, les formats et la reproduction à l’octet près dans le même environnement. La relecture documentaire a porté sur neuf examens couvrant les cinq contextes, les trois partitions et les trois formats. Le [journal du jour 03](../docs/daily_logs/day_03.md) détaille les cas relus.

Le langage est issu de cinq gabarits et couvre une fraction du vocabulaire clinique. Les mesures, la qualité d’image et les parcours suivent des règles simplifiées. Les scans simulés restent homogènes et ne reproduisent pas les défauts complexes des archives. Le corpus sert au développement et à l’évaluation expérimentale sur données synthétiques. Il ne permet pas d’établir la performance sur des dossiers réels, une validation clinique ou une valeur diagnostique. Les performances OCR et RECIST restent à mesurer.
