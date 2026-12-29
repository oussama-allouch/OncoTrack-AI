# Déploiement de recherche

Le déploiement de référence est local. [Installation et variables](installation_guide.md)

```sh
docker compose config --quiet
docker compose up --build --wait
docker compose ps --all
docker compose exec backend python -m alembic current
curl -f http://127.0.0.1:8000/api/v1/health/ready
curl -f http://127.0.0.1:5173/openapi.json
```

La révision attendue est `0004`. Les ports de l’interface et de l’API sont limités à la boucle locale. La base reste sur le réseau Compose. Le service de migration réemploie l’image backend. En cas de blocage, lire `docker compose logs migrate backend db` puis vérifier la configuration et l’état du volume.

`docker compose down` arrête les services en conservant le volume. Avant toute mise à jour d’un environnement de démonstration qui doit conserver ses dossiers, sauvegarder PostgreSQL selon les procédures locales et contrôler la compatibilité des migrations. Le parcours automatisé crée et supprime son propre volume.

L’image backend livre Tesseract et le corpus RECIST versionné. Les modèles et leurs serveurs sont des dépendances optionnelles installées sur le poste de recherche. Les ressources de démonstration générées peuvent être montées en lecture seule sur `/data/generated` si une importation complète est souhaitée. [Architecture du déploiement](architecture/integration-deploiement.md) · [Workflow GitHub](../.github/workflows/integration.yml)

Pour cette version, réserver l’accès au poste de démonstration. Un hébergement partagé nécessiterait notamment isolation des dossiers et comptes, TLS, gestion centralisée des secrets, limites adaptées et revue de sécurité de l’environnement.
