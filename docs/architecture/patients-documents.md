# Dossiers patients et documents

Le jour 15 enrichit l’espace de recherche du jour 14 avec les écrans de gestion des patients synthétiques, l’historique des examens et l’import de comptes rendus PDF/TXT. Les vues utilisent les sessions et les rôles déjà fournis par l’API locale.

## Parcours dans l’interface

Après migration de la base et provisionnement d’un compte local, ouvrir le [tableau de bord](frontend-dashboard.md) et se connecter.

1. Dans **Patients**, rechercher un dossier par code ou contexte oncologique. L’administrateur peut créer un patient synthétique avec un code unique, puis modifier son contexte. Le code reste stable.
2. Ouvrir le dossier ou la rubrique **Examens**. La chronologie liste les examens par date et identifiant. L’administrateur peut créer un examen avec code, date ISO, modalité, épaisseur de coupe facultative et indication d’examen de référence.
3. Depuis un examen, choisir **Voir les documents** ou utiliser la rubrique **Documents** pour sélectionner le dossier et l’examen.
4. Sélectionner ou déposer un PDF/TXT, lancer l’import et attendre la fin du traitement. Ouvrir le document pour consulter ses pages, son texte normalisé et ses métadonnées, ou télécharger la source.

Les deux rôles peuvent consulter les dossiers, traiter les documents existants et importer des fichiers. La création et la modification des informations relatives aux patients et la création des examens restent réservées à l’administrateur. PostgreSQL impose les codes uniques, l’appartenance des documents aux examens et au plus un examen de référence par patient.

| Route frontend | Fonction |
| --- | --- |
| `#patients`, `#patients/{patient_id}` | Recherche paginée, création et consultation/modification du dossier. |
| `#examinations`, `#examinations/{patient_id}` | Choix du dossier et historique des examens. |
| `#documents`, `#documents/{patient_id}` | Choix du dossier et de l’examen. |
| `#documents/{patient_id}/{examination_id}` | Liste, import et actualisation des documents de l’examen. |
| `#documents/{patient_id}/{examination_id}/{document_id}` | Métadonnées, traitement, aperçu et téléchargement. |

Les liens conservent les identifiants entiers des enregistrements. Les vues vérifient l’appartenance de l’examen au patient et du document à l’examen avant d’afficher les informations. La recherche utilise `GET /api/v1/patients?q=…` sur le code et le contexte, sans distinction de casse. Les caractères spéciaux de recherche sont traités littéralement. Les listes demandent 13 enregistrements et en affichent 12 par page, le dernier indiquant l’existence d’une page suivante. Les requêtes de consultation sont annulées au changement d’écran. Les réponses `401` ferment la session locale et effacent les vues protégées.

## Traitement et progression

L’import envoie les octets via `POST /api/v1/examinations/{id}/documents`, avec `X-Filename` et le type adapté au suffixe. Le client vérifie l’extension, le nom ASCII et une taille comprise entre un octet et 20 Mio. Le serveur applique toujours ses contrôles de signature, de taille et de contenu, PDF/OCR/TXT. Les erreurs sont présentées avec des messages génériques et l’import invalide ne crée pas de document.

L’interface affiche la progression de transfert réellement mesurée par le navigateur. Lorsque les octets ont été transmis, elle affiche un indicateur indéterminé pendant le traitement et la normalisation synchrones sur le serveur. Le statut final vient de la réponse API et de l’enregistrement PostgreSQL. Les états enregistrés sont `pending`, `processed` et `failed`, présentés comme « À traiter », « Traité » et « Échec ».

L’action **Traiter le document** utilise le flux existant pour les sources du corpus encore en attente ou en échec. En cas d’interruption ou d’annulation de l’attente côté navigateur, le serveur peut achever la requête. L’utilisateur peut actualiser la liste pour constater l’état réel avant de relancer un import.

## Aperçu et provenance

Le serveur fournit désormais `GET /api/v1/documents/{document_id}/preview/{page}` pour une page PDF numérotée à partir de 1. Il relit les octets à partir du stockage vérifié par taille et SHA-256 et rend l’image avec PyMuPDF. Le rendu RGB statique, sans annotations, est limité à environ 1600 pixels sur son côté le plus long. Les contrôles de format, nombre de pages, dimensions et droits sont appliqués. Le verrou de traitement autorise une attente brève pour les rendus simultanés et retourne `503` si le processeur reste occupé.

L’aperçu affiche le PNG de la page choisie et permet de basculer vers le texte normalisé préservé par l’API. Les numéros de page, la provenance de lecture (couche texte PDF, OCR, TXT ou page vide) et l’empreinte SHA-256 sont explicites. Les URL d’objet de l’aperçu sont révoquées au changement de page ou d’écran. Le téléchargement appelle la route authentifiée de la source et restitue les octets vérifiés.

La consultation du texte prépare la suite de l’analyse. Les observations, les surlignages de preuves et les décisions cliniques seront intégrés aux interfaces d’analyse lors du jour 16. Les comptes rendus et décisions restent dans le périmètre synthétique de recherche.

## Vérification

Les tests Node du client vérifient les routes, la pagination, les formulaires, les erreurs HTTP, les fichiers, les coordonnées de page, le transfert binaire et l’annulation. Les tests PostgreSQL/FastAPI vérifient la recherche, le rendu authentifié, les bornes et l’intégrité des sources. Le [journal du jour 15](../daily_logs/day_15.md) détaille les contrôles sur le navigateur et les fichiers synthétiques réels.
