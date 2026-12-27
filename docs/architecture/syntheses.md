# Pré-comptes rendus et export PDF

Ouvrez **Analyses IA** et validez une relecture sourcée. **Créer un pré-compte rendu** rassemble les observations de cet examen et les passages justificatifs. Pour inclure un calcul longitudinal, ouvrez **Suivi RECIST**, choisissez les versions validées, confirmez les correspondances et lancez le calcul. La même action génère alors une synthèse des examens sélectionnés. Le serveur recalcule RECIST à partir des identifiants de relecture et des correspondances confirmées.

Dans **Synthèses**, ouvrez le dossier puis le pré-compte rendu. Comparez les observations aux citations numérotées. Les liens renvoient aux documents du dossier. Le texte précise les identifiants d’extraction et de relecture, la page et les bornes du texte normalisé, ainsi que les empreintes SHA-256. Les champs inconnus, les mesures manquantes et les alertes du moteur restent visibles. Les nouvelles lésions font l’objet d’une lecture distincte.

## Décision et export

Un compte local authentifié peut générer et relire une synthèse. Le passage de **À relire** vers **Approuvée** ou **Rejetée** exige un motif. La décision enregistre le compte et la date, puis clôt la version. Si une source a changé avant l’approbation, créez une nouvelle synthèse à partir de la relecture la plus récente. Une synthèse approuvée conserve le texte, les références et le contexte de sa décision.

**Télécharger le PDF** apparaît après approbation. Le serveur rend un PDF textuel paginé avec le motif de la décision et les extraits, via PyMuPDF. Le PDF est produit en mémoire à chaque téléchargement. Le brouillon est construit à partir d’un gabarit déterministe et de données synthétiques, avec un maximum de 120 000 caractères et 2 500 lignes. Le statut d’approbation concerne la synthèse de recherche. Le calcul détaillé porte sur les lésions cibles et reste soumis à une interprétation humaine. [Périmètre scientifique](../research/moteur-recist.md)

## Contrat HTTP

Les routes sont sous `/api/v1` et nécessitent une session locale.

| Opération | Route | Données |
| --- | --- | --- |
| Lister par patient | `GET /patients/{patient_id}/reports` | `offset` et `limit` pour la pagination. |
| Générer | `POST /patients/{patient_id}/reports` | `review_id` pour un examen, ou `review_ids`, `targets` et `confirmed: true` pour RECIST. |
| Lire | `GET /reports/{report_id}` | Texte de la synthèse, références et statut. |
| Approuver ou rejeter | `POST /reports/{report_id}/decision` | `status` (`approved` ou `rejected`) et `reason`. |
| Exporter | `GET /reports/{report_id}/pdf` | Pièce jointe `application/pdf` pour une synthèse sourcée et approuvée. |

La migration `0004` étend la table `generated_reports` avec les références figées et le motif de décision. Elle conserve les synthèses antérieures en consultation. La génération, la décision et le téléchargement produisent des entrées d’audit avec des identifiants et le statut utile, sans recopier le texte ni les extraits.
