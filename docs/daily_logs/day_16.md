# Jour 16 ? Interface d?analyse IA

Le parcours a ?t? d?velopp? le 24 d?cembre 2026. La v?rification et la publication reprennent le 27 d?cembre 2026 ? partir des changements locaux.

- Ajout des rubriques **Analyses IA** et **Suivi RECIST**. La premi?re affiche les extractions, le texte normalis? et les passages surlign?s. Le r?viseur peut corriger les champs et les preuves, puis enregistrer un brouillon, une validation ou un rejet motiv?.
- La migration `0003` conserve chaque version de relecture et son auteur. L?extraction originale reste consultable et les contr?les sont recalcul?s c?t? serveur.
- Le suivi affiche les trajectoires et leurs lacunes. Le calcul v?rifie les correspondances confirm?es, les relectures valid?es et la pr?sence des examens interm?diaires. Le r?sultat des cibles reste exp?rimental.

Le contr?le Edge avec PostgreSQL et Regex a utilis? trois examens fictifs. Il a v?rifi? le surlignage, la correction d?une mesure incoh?rente, la sauvegarde et le passage en `NE` apr?s retrait d?une correspondance. Le cas complet a donn? `PR` pour les sommes 20, 16 et 13 mm. Les largeurs de 320 ? 1440 pixels ont ?t? contr?l?es. Une incoh?rence de s?rialisation de l??paisseur de coupe a ?t? corrig?e avant ce parcours. Ces r?sultats v?rifient le fonctionnement du prototype sur des donn?es synth?tiques.

Voir les contr?les de non-r?gression dans le [suivi du projet](../../PROGRESS.md). Le commit de cette ?tape est retrouv? avec `git log -1 --format=%H -- docs/daily_logs/day_16.md`.
