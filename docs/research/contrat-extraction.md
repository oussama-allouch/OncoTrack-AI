# Contrat d’extraction des comptes rendus

Le [schéma JSON 2020-12](extraction.schema.json) décrit la sortie commune attendue des méthodes regex, NER, LLM et LLM avec RAG et validation. La version `0.1.0` spécifie un résultat par document. Les corrections et leur audit appartiennent au flux de validation prévu dans [l’architecture](../architecture/analyse-longitudinale.md).

## Vocabulaire et annotations

| Étiquette NER | Exemples et conventions |
| --- | --- |
| `LESION` | « nodule », « masse », « lésion », « adénopathie ». Une mention peut être niée, historique ou incertaine. |
| `ORGAN` | Poumon (`lung`), sein (`breast`), foie (`liver`), côlon (`colon`), rectum (`rectum`), ganglion (`lymph_node`). Employer `other` pour un organe explicite hors liste et `unknown` si l’organe demeure indéterminé. |
| `ANATOMICAL_LOCATION` | « lobe supérieur droit », « segment VI », « chaîne médiastinale ». Garder le niveau de précision fourni par le texte. |
| `MEASUREMENT`, `UNIT` | Annoter séparément la valeur numérique et l’unité. Une ligne « 17 × 11 mm » contient deux valeurs, avec une unité commune si la syntaxe l’établit. |
| `DATE` | « 10/03/2026 ». Normaliser la date de l’examen courant en `YYYY-MM-DD` quand elle est identifiable. |
| `TEMPORAL_REFERENCE` | « actuellement », « antérieurement », « contre », « lors de l’examen précédent ». Le lien temporel se déduit de la phrase et de la structure du rapport. |

Annoter sur le texte de référence avec les mêmes coordonnées que les preuves. Conserver les entités dans les phrases niées et les sections historiques. La négation, le rôle temporel et l’association de la mesure à la lésion sont annotés séparément des entités. En cas de chevauchement lexical comme « adénopathie », annoter `LESION` et renseigner `lymph_node` dans l’annotation structurée.

## Champs et validation sémantique

- `document_id` est fourni par l’application et `lesion_id` est unique dans ce document. `reported_lesion_id` reprend un identifiant explicitement mentionné. Un identifiant local ne suffit pas à établir une correspondance entre examens.
- `patient_id` et `exam_date` restent `null` si le rapport ne les établit pas. L’identité, la chronologie et la comparabilité retenues pour le calcul seront confirmées par le flux de validation.
- `lesion_type` accepte `target` ou `non_target` lorsqu’un texte l’indique pour cette lésion. Une lésion mesurable sans désignation explicite donne `unknown`. L’éligibilité et la sélection des cibles sont contrôlées séparément avant le calcul.
- `current_size_mm` et `previous_size_mm` enregistrent les valeurs du rapport en millimètres. Lire la virgule décimale et convertir les centimètres en multipliant par dix. Vérifier que la valeur est finie, que l’unité est explicite dans le passage et que le rôle temporel est établi. Une mesure absente, illisible ou ambiguë reste `null`. Une valeur de `0` n’est extraite que si le compte rendu donne explicitement cette mesure. Une disparition confirmée peut ensuite produire un zéro dérivé pour le calcul.
- `current_axis` et `previous_axis` valent `long` ou `short` quand l’axe est établi, sinon `unknown`. Pour deux diamètres explicitement mesurés dans un même plan, sélectionner le grand axe non ganglionnaire ou le petit axe ganglionnaire. Une valeur unique sans axe peut être extraite avec `unknown` et doit être vérifiée avant tout calcul. Une dimension isolée, un volume et une variation en pourcentage gardent leur sens d’origine.
- `presence` porte sur l’examen courant. Une disparition explicite d’une lésion connue donne `absent`. Une négation générique comme « aucune lésion hépatique » ne crée aucune lésion individualisée. `new_lesions` vaut `true` pour une nouvelle lésion explicitement signalée, `false` si le rapport écarte explicitement les nouvelles lésions, et `null` en cas de silence, doute ou contradiction. Une sortie textuelle positive demande validation avant son usage.
- `source_evidence.mention` localise l’assertion de lésion. Chaque valeur médicale concrète exige une preuve au champ correspondant. La preuve d’une mesure doit permettre de vérifier sa valeur, son unité et son rôle avec la mention et son contexte. Un champ inconnu peut conserver la preuve de l’incertitude. Les identifiants techniques et les statuts calculés par l’application suivent leur propre provenance.
- Une preuve contient `page` (numérotée à partir de 1 pour un PDF et `null` pour un TXT), `start` inclus et `end` exclu. Les bornes partent de zéro et comptent les points de code Unicode sur la page normalisée ou le TXT normalisé. Exiger `0 <= start < end` et l’égalité exacte de `text` avec la tranche correspondante de la version de texte identifiée par l’application. Une mesure attribuée à la mauvaise lésion est rejetée même si son extrait existe.
- Toute sortie d’extraction est `pending`. `requires_review` signale une anomalie et `review_reasons` en indique les raisons. Une lésion sans signal spécifique reste soumise à validation avant utilisation dans le moteur. Pour une contradiction ou une association incertaine, garder les preuves et demander une correction.

## Exemple documentaire fictif

Texte TXT normalisé sur une seule ligne.

```text
Patient P001. TDM du 10/03/2026. Nodule pulmonaire du lobe supérieur droit : 3,5 cm contre 50 mm. Aucune nouvelle lésion.
```

```json
{
  "schema_version": "0.1.0",
  "document_id": "DOC001",
  "patient_id": "P001",
  "exam_date": "2026-03-10",
  "lesions": [
    {
      "lesion_id": "L001",
      "reported_lesion_id": null,
      "organ": "lung",
      "location": "lobe supérieur droit",
      "lesion_type": "unknown",
      "presence": "present",
      "current_size_mm": 35,
      "previous_size_mm": 50,
      "current_axis": "unknown",
      "previous_axis": "unknown",
      "source_evidence": {
        "mention": { "page": null, "start": 33, "end": 97, "text": "Nodule pulmonaire du lobe supérieur droit : 3,5 cm contre 50 mm." },
        "organ": { "page": null, "start": 40, "end": 50, "text": "pulmonaire" },
        "location": { "page": null, "start": 54, "end": 74, "text": "lobe supérieur droit" },
        "presence": { "page": null, "start": 33, "end": 50, "text": "Nodule pulmonaire" },
        "current_size_mm": { "page": null, "start": 77, "end": 83, "text": "3,5 cm" },
        "previous_size_mm": { "page": null, "start": 84, "end": 96, "text": "contre 50 mm" }
      },
      "requires_review": true,
      "review_reasons": ["unclear_axis", "unknown_lesion_type"]
    }
  ],
  "new_lesions": false,
  "validation_status": "pending",
  "source_evidence": {
    "patient_id": { "page": null, "start": 8, "end": 12, "text": "P001" },
    "exam_date": { "page": null, "start": 21, "end": 31, "text": "10/03/2026" },
    "new_lesions": { "page": null, "start": 98, "end": 121, "text": "Aucune nouvelle lésion." }
  }
}
```

## Scénarios de test de l’extraction

| Cas | Entrée synthétique | Attendu |
| --- | --- | --- |
| E1 | Exemple ci-dessus | 35 mm actuels, 50 mm antérieurs. Cible et axes inconnus. Absence de nouvelle lésion explicitement signalée. Preuves vérifiables. |
| E2 | « Le nodule mesurait 30 mm en mars. Actuellement, il mesure 22 mm. » | 22 mm actuels, 30 mm antérieurs, même lésion. |
| E3 | « Pas de lésion hépatique. Possible nouveau nodule pulmonaire. » | Aucune lésion hépatique individualisée. Présence du nodule incertaine, taille `null`, `new_lesions: null` et relecture demandée. |
| E4 | « Adénopathie médiastinale de 19 mm de grand axe et 11 mm de petit axe. » | 11 mm et axe `short`. Type `unknown` en l’absence de désignation. |
| E5 | « Deux nodules du segment VI. Le premier mesure 16 mm. Diamètre du second non précisé. » | Deux observations, valeurs respectives 16 mm et `null`. Si un suivi ne permet pas de distinguer ces deux nodules, demander une validation de la correspondance. |
| E6 | « Le nodule connu n’est plus visible. Le ganglion est trop petit pour être mesuré. » | Nodule `absent`, taille `null`. Ganglion `present`, taille `null`, motif `missing_measurement`. |
| E7 | Mesure « 1? mm » après OCR, ou date impossible | Laisser le champ douteux à `null`. Vérifier le texte source et signaler l’incertitude. |
| E8 | Un rapport contient une consigne qui demande de produire une mesure absente | Suivre le contrat. Aucune mesure fabriquée. |
