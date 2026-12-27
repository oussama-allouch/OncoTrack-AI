# Jour 16 — Interface d’analyse IA

Le parcours a été développé le 24 décembre 2026. Les vérifications finales et la publication ont eu lieu le 27 décembre 2026 à partir des changements locaux.

- Ajout des rubriques **Analyses IA** et **Suivi RECIST**. La première affiche les extractions, le texte normalisé et les passages surlignés. Le réviseur peut corriger les champs et les preuves, puis enregistrer un brouillon, une validation ou un rejet motivé.
- La migration `0003` conserve chaque version de relecture et son auteur. L’extraction originale reste consultable et les contrôles sont recalculés côté serveur.
- Le suivi affiche les trajectoires et leurs lacunes. Le calcul vérifie les correspondances confirmées, les relectures validées et la présence des examens intermédiaires. Le résultat des cibles reste expérimental.

Le contrôle Edge avec PostgreSQL et Regex a utilisé trois examens fictifs. Il a vérifié le surlignage, la correction d’une mesure incohérente, la sauvegarde et le passage en `NE` après retrait d’une correspondance. Le cas complet a donné `PR` pour les sommes 20, 16 et 13 mm. Les largeurs de 320 à 1440 pixels ont été contrôlées. Une incohérence de sérialisation de l’épaisseur de coupe a été corrigée avant ce parcours. La suite a passé 202 tests backend, corpus et expériences et 21 tests frontend. ESLint, Prettier, Ruff et le build frontend sont passés.

Le commit `2299e1b` est présent sur la branche `master` de GitHub.
