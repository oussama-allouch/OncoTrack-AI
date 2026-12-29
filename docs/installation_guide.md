# Installation locale

Utiliser des données synthétiques et une machine locale. Le parcours par défaut utilise Regex. Prérequis natifs : Python 3.12 ou 3.13, Node.js 24, PostgreSQL 18 et, pour les PDF scannés, Tesseract avec la langue `fra`. Docker et le plugin Compose remplacent les services natifs pour la démonstration de base.

```sh
git clone https://github.com/oussama-allouch/OncoTrack-AI.git
cd OncoTrack-AI
```

## Docker Compose

Copier `.env.example` vers `.env` (`Copy-Item .env.example .env` sous PowerShell), puis définir localement `POSTGRES_PASSWORD`. Les autres réglages sont `POSTGRES_USER`, `POSTGRES_DB`, `FRONTEND_PORT` et `BACKEND_PORT`.

```sh
docker compose config --quiet
docker compose up --build --wait
docker compose ps --all
docker compose exec backend python -m app.users research-admin --role admin
docker compose exec backend python -m app.users research-reviewer --role reviewer
```

L’interface est disponible sur [5173](http://127.0.0.1:5173), Swagger sur [5173/docs](http://127.0.0.1:5173/docs) et la disponibilité API sur [8000/api/v1/health/ready](http://127.0.0.1:8000/api/v1/health/ready). Alembic est exécuté par le service `migrate`, qui doit s’arrêter avec le code 0.

## Windows natif

Créer dans PostgreSQL une base de développement vide et un compte propriétaire. Exécuter ces commandes en PowerShell depuis la racine en adaptant les variables au compte créé.

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt
$env:POSTGRES_HOST = '127.0.0.1'
$env:POSTGRES_PORT = '5432'
$env:POSTGRES_USER = 'oncotrack'
$env:POSTGRES_DB = 'oncotrack'
$env:POSTGRES_PASSWORD = Read-Host 'Mot de passe PostgreSQL' -MaskInput
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.users research-admin --role admin
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

`-MaskInput` requiert PowerShell 7. Dans un deuxième terminal, depuis la racine :

```powershell
cd frontend
npm ci
npm run dev
```

Vite transmet les routes API et Swagger au backend local. Pour vérifier le modèle de langue OCR, utiliser `tesseract --list-langs`. `TESSERACT_CMD` permet de renseigner le chemin de l’exécutable. [Configuration OCR](architecture/traitement-documents.md)

## Modèles optionnels

Les poids restent dans `experiments/artifacts/`, ignoré par Git. Les commandes ci-dessous s’exécutent à la racine, avec l’environnement virtuel actif.

1. Générer le corpus via `python -m pip install --require-hashes -r data/synthetic/requirements.txt` puis `python -m data.synthetic.generate --seed 20261211`.
2. Installer spaCy via `python -m pip install --require-hashes -r backend/requirements.txt -r backend/requirements-ner.txt`, puis entraîner avec `python -m experiments.scripts.train_ner --dataset data/generated --results experiments/artifacts/ner/validation.json`. Le modèle se trouve dans `experiments/artifacts/ner/model`.
3. Installer llama.cpp et les poids Qwen GGUF selon les instructions du README. Configurer `ONCOTRACK_LLM_MODEL` et `ONCOTRACK_LLM_URL` dans le processus backend natif. Le serveur doit écouter sur la boucle locale et accepter les sorties JSON structurées.
4. Installer les dépendances RAG et télécharger la révision Potion documentée. Utiliser les commandes de vérification et les chemins du guide RAG. [Poids Qwen et commande](../README.md#local-llm-extraction) · [Installation Potion et FAISS](research/rag.md)

[Commandes de test](testing_report.md) · [Parcours de démonstration](demo_guide.md)
