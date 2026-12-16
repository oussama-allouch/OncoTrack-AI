# Extraction structurée avec un LLM local

## Configuration

Le mode `--llm` appelle un serveur local qui accepte un schéma JSON sur `POST /v1/chat/completions`. `llama-server` peut servir un modèle GGUF sur cet endpoint. Configurer les variables dans le terminal qui lance `app.extraction`. [API de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md#post-v1chatcompletions-openai-compatible-chat-completions)

| Variable | Valeur attendue |
| --- | --- |
| `ONCOTRACK_LLM_MODEL` | Nom ou alias du modèle chargé par le serveur, obligatoire en mode LLM. |
| `ONCOTRACK_LLM_URL` | URL HTTP de bouclage se terminant par `/v1`. Par défaut `http://127.0.0.1:8080/v1`. |
| `ONCOTRACK_LLM_TIMEOUT` | Délai réseau en secondes, `120` par défaut. |

La requête utilise une température de zéro et une limite de 4 096 tokens générés. Le texte normalisé d’un rapport est limité à 12 000 caractères. Prévoir une fenêtre de contexte qui couvre le texte, la consigne et la sortie générée. Le serveur et les poids sont installés séparément du backend. [Exemple de lancement](../../README.md#local-llm-extraction)

## Validation et conservation des preuves

Le message système décrit les règles d’extraction en français. Le message utilisateur transmet les pages normalisées et leurs numéros comme données JSON. Le serveur reçoit le schéma du brouillon et produit une réponse unique. [Validation stricte avec Pydantic](https://docs.pydantic.dev/latest/concepts/strict_mode/)

1. Pydantic contrôle les types, les champs autorisés, les dates et les valeurs de mesure. Les valeurs incertaines ou absentes gardent `null` ou `unknown`. Une négation générique ne constitue pas une lésion individualisée.
2. L’application vérifie l’unicité de chaque citation dans la page ou dans la mention de la lésion. Elle calcule les bornes Unicode à partir du texte normalisé et vérifie qu’une mesure citée correspond à la valeur avec l’unité d’origine. Les bornes et les identifiants techniques sont générés localement.
3. L’application remplace une valeur sans citation par `null` ou `unknown` et ajoute un motif de relecture si la valeur concernait une lésion. Les résultats valides suivent le [contrat commun](contrat-extraction.md) et restent `pending`. Une réponse invalide ou une citation introuvable, ambiguë ou située hors de la mention fait échouer l’extraction. La CLI signale l’erreur sans reproduire le corps de la réponse.

## Portée

Les vérifications de provenance permettent de relire chaque observation. Le sens des citations, la négation, le rôle temporel et le rattachement clinique restent soumis à relecture. Une lésion et ses preuves doivent tenir dans un passage d’une page. La qualité dépend du modèle et du compte rendu. Le test réservé et l’évaluation clinique restent à réaliser. [Journal de vérification](../daily_logs/day_08.md)

Pour reproduire la vérification courte, extraire un TXT contenant « Nodule pulmonaire mesurant 12 mm. » avec le modèle Qwen2.5-3B-Instruct Q4_K_M. Le contrôle a conservé la mesure courante de 12 mm et laissé l’axe à `unknown`. La même configuration a rejeté une mesure mal citée dans le rapport synthétique complet référencé dans le README. [Fiche du modèle](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF)
