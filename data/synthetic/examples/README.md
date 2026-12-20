# Exemples annotés de l’entraînement

Ces documents proviennent de la génération `20261211`. Le fichier [annotations.jsonl](annotations.jsonl) contient les trois résultats, leurs preuves textuelles, leurs entités NER et leurs correspondances longitudinales. Le champ `path` désigne le fichier dans ce dossier.

| Exemple | Particularité |
| --- | --- |
| [DOC-P051-E02.txt](DOC-P051-E02.txt) | Mesures hépatiques en centimètres et millimètres. |
| [DOC-P014-E02.pdf](DOC-P014-E02.pdf) | Disparition de lésion avec mesure historique. |
| [DOC-P006-E02.pdf](DOC-P006-E02.pdf) | PDF scanné sans couche texte avec nouvelle lésion ganglionnaire et petit axe. |

Le fichier [recist-assessment.json](recist-assessment.json) est un cas pédagogique indépendant avec sélection et validation simulées. Il sert à vérifier les calculs du moteur RECIST sur trois visites. [Guide du moteur](../../../docs/research/moteur-recist.md)

Le fichier [longitudinal-tracking.json](longitudinal-tracking.json) contient les sorties Regex du texte canonique de trois visites du patient synthétique d’entraînement P051. Il conserve les preuves d’extraction et permet de reconstruire les deux historiques proposés avec `python -m app.longitudinal` depuis `backend/`. [Guide du suivi](../../../docs/research/suivi-longitudinal.md)
