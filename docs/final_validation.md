# Validation finale du prototype

**Date** 29 décembre 2026 · **Périmètre** Recherche locale sur données synthétiques.

| Critère essentiel | Preuve de validation |
| --- | --- |
| Démarrage | Compose sur volume neuf, API disponible et build servi par Nginx. |
| Parcours principal | Dossier, examens, PDF/TXT, OCR, relecture, suivi et PDF approuvé. |
| Base de données | PostgreSQL 18, schéma contrôlé par les migrations et les tests de persistance. |
| Inférence | Regex testé en navigateur, checkpoint spaCy et Qwen en CLI avec et sans RAG. |
| RECIST | Catégories des cibles, seuils, nadir et abstentions testés. |
| Résultats scientifiques | Métriques du jeu réservé, faible couverture et limites documentées. |
| Démonstration | Scénario Playwright, parcours manuel et captures réelles. |
| Suites essentielles | 206 tests Python, 22 tests frontend et un scénario navigateur réussi. |
| Installation | Commandes Compose vérifiées et procédure native et optionnelle documentée. |
| Sécurité et confidentialité | Vérifications d’accès, d’entrée et des dépendances. Limites locales documentées. |
| Publication | Commit et état du tag vérifiables dans GitHub. [Dépôt](https://github.com/oussama-allouch/OncoTrack-AI) |

## Revue défensive

- Les identifiants de base sont fournis à l’exécution. `.env`, environnements virtuels, corpus généré et checkpoints locaux sont exclus par Git. La recherche dans les ajouts successifs de l’historique accessible n’a détecté aucun motif de clé privée, jeton courant ou URL PostgreSQL contenant des identifiants. Ce contrôle par motifs a un périmètre limité.
- L’API contrôle les rôles et les sessions, dont la révocation. La pile est locale, utilise le même domaine pour l’interface et l’API et n’active pas de middleware CORS permissif. Le serveur optionnel llama.cpp est distinct et doit rester sur la boucle locale.
- Les services vérifient les fichiers par type, taille, traitement et empreinte. L’accès à la source importée est authentifié. Les références vers les fichiers du corpus sont résolues sous le répertoire autorisé. Le rendu de pages est borné et son résultat est un PNG.
- La couche d’accès utilise SQLAlchemy et des paramètres structurés pour les valeurs. Les erreurs de validation n’incluent pas la valeur soumise. Les journaux d’accès locaux peuvent révéler des identifiants techniques dans les chemins. Les originaux sont conservés et téléchargés avec leurs octets, donc un PDF importé peut conserver ses métadonnées. Le protocole exige des documents synthétiques.
- Les audits de dépendances Python d’exécution et npm n’ont signalé aucun avis connu. Les images système, le binaire llama.cpp, les verrous installés en option et les vulnérabilités inconnues demandent des vérifications distinctes. Le déploiement de référence ne fait pas office d’audit de production.

## Fonctionnalités et limites

Le prototype couvre l’extraction textuelle, le suivi et un calcul limité aux cibles. Le terme « aperçu » désigne les pages d’un compte rendu. Le périmètre ne comprend ni DICOM, ni segmentation, ni diamètre déduit de pixels, ni réponse globale RECIST. La correction et l’approbation sont réalisées par des comptes de démonstration. Le faible rappel de mesures sur les gabarits réservés et la portée de l’autorisation par rôle limitent les interprétations et les usages.

[Tests et environnement](testing_report.md) · [Rapport scientifique et références](FINAL_REPORT.md) · [Parcours de démonstration](demo_guide.md)
