# Recherche documentaire RECIST pour l’extraction RAG

## Corpus et citations

Le corpus `0.1.0` contient neuf synthèses en français couvrant les axes, les ganglions, la sélection des cibles, les références temporelles, l’évolution des foyers et la comparabilité des acquisitions. Chaque section associe une synthèse rédigée pour le projet à la publication et au passage d’origine. [Corpus versionné](../../data/knowledge/recist-fr.json) · [Publication RECIST 2009](https://pubmed.ncbi.nlm.nih.gov/19097774/) · [Clarification de 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC5737828/#S3) · [FAQ EORTC](https://recist.eortc.org/recist-1-1/)

Le pipeline découpe chaque section en segments de 450 caractères au plus. La citation contient un identifiant stable, la version du corpus, le titre, l’URL et le repère dans la publication. `start` et `end` délimitent la tranche de texte dans la synthèse locale, avec une borne finale exclusive.

Les titres de section et leurs segments sont encodés avec `potion-multilingual-128M`. Les vecteurs normalisés sont indexés en mémoire via `IndexFlatIP`. Les longs textes de requête sont aussi segmentés et chaque passage est classé selon sa meilleure similarité avec un segment de requête. [Fiche du modèle](https://huggingface.co/minishlab/potion-multilingual-128M) · [Produit scalaire et similarité cosinus dans FAISS](https://github.com/facebookresearch/faiss/wiki/MetricType-and-distances)

## Installation

Depuis la racine du dépôt et dans l’environnement virtuel du backend, installer les dépendances verrouillées puis télécharger la révision du modèle utilisée pour la vérification. Le téléchargement des trois fichiers représente environ 531 Mo. Le dossier de destination est ignoré par Git.

```sh
python -m pip install --require-hashes -r backend/requirements.txt -r backend/requirements-rag.txt
python -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='minishlab/potion-multilingual-128M', revision='73908c3438cf03b6a01bcb9611d62b23d0726f08', local_dir='experiments/artifacts/rag/potion-multilingual-128M', allow_patterns=['config.json', 'tokenizer.json', 'model.safetensors'])"
```

## Recherche et extraction

Depuis `backend/`, chercher les passages pour une question en français. Les commandes de recherche et d’extraction chargent les poids locaux.

```sh
python -m app.knowledge "Quel diamètre utiliser quand des adénopathies confluent ?" --model ../experiments/artifacts/rag/potion-multilingual-128M --top-k 3
```

Le mode `--rag-model` utilise le même serveur de génération local que le mode `--llm`. Il récupère jusqu’à trois passages à partir du texte normalisé du rapport et les fournit comme contexte terminologique dans le message système. Le message utilisateur conserve les pages du rapport. [Exemple CLI et configuration](../../README.md#recist-knowledge-retrieval)

- `extraction` respecte le [contrat JSON](extraction.schema.json). La résolution des preuves du patient cherche les citations exclusivement dans le compte rendu normalisé.
- `knowledge_citations` contient les passages effectivement transmis au modèle. L’application produit directement les références, quelle que soit l’interprétation faite par le modèle.

## Vérification et limites

Depuis la racine, exécuter le contrôle de pertinence avec le même modèle local.

```sh
python -m experiments.scripts.evaluate_retrieval --model experiments/artifacts/rag/potion-multilingual-128M
```

Sur neuf questions rédigées pour couvrir le corpus, la section attendue arrive sept fois en première position et huit fois parmi les trois premières. Le classement manque la section de sélection des cibles dans les trois premiers résultats pour la question formulée avec « foyers ». Ce contrôle mesure le classement des passages sur un petit ensemble préparé pour le corpus. Le gain éventuel sur les comptes rendus réservés reste à mesurer. [Journal de vérification](../daily_logs/day_09.md)
