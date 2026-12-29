# evse-hybrid-assistant

Assistant hybride local / API sensible à l'incertitude, basé sur **Evidential Semantic Entropy (EVSE)** (*Kunitomo-Jacquin et al., EACL 2026*). Un LLM local génère $M = 5$ réponses courtes et leurs probabilités ; si l'incertitude (EVSE) dépasse un seuil, la question est escaladée vers un LLM externe via API.

## Project Structure

```text
evse-hybrid-assistant/
├── .claude/
│   └── settings.json          # Garde-fous locaux du repo
├── .gitignore                 # Exclut .env, caches, runs, gros poids
├── .env.example               # Noms de variables sans secrets
├── README.md                  # Setup, démo + déclaration d'usage IA générative
├── requirements.txt
├── docs/
│   └── report.md              # Rapport technique 2-3 pages
├── vendor/                    # Code tiers : adaptation steps 2-5 de EvidentialSemanticEntropy
│   └── UPSTREAM_NOTES.md      # Commit/source, licence + modifications pour l'oral
├── src/
│   ├── llm_local.py           # Génération M=5 + récupération log-probs
│   ├── evse_scoring.py        # Wrapper maison EVSE & SE (appelle vendor/)
│   ├── router.py              # Seuil d'escalade vers l'API
│   ├── llm_api.py             # Appel LLM haut niveau (uniquement si escalade)
│   ├── eval_triviaqa.py       # 50 questions, AUROC, choix du seuil
│   └── app.py                 # UI Streamlit / Gradio / CLI
├── data/
│   └── cache/                 # Ignoré par Git : réponses M=5 & probas sur disque
└── tests/
    └── test_sanity_evse.py    # Vérifie 1.83 et 2.20 avant tout run GPU
```

## Team & Context

* **Course:** ESILV — Generative AI Final Project (`MESIIN594526`)
* **TD Group:** `CDOF3`
* **Members:** `<Prénom Nom — Solo ou liste des membres>`
* **Reference implementation:** `lucieK-J/EvidentialSemanticEntropy` (étapes 2–5 adaptées dans `vendor/` / `src/evse/`, voir `vendor/UPSTREAM_NOTES.md`)

## Setup & Installation

1. Créer l'environnement Python et installer les dépendances :
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Configurer les variables d'environnement (sans committer de secrets) :
   ```bash
   cp .env.example .env
   # Renseigner la clé API du modèle d'escalade et le seuil EVSE
   ```
3. Vérifier le *sanity check* EVSE/SE (attendu : **1.83** et **2.20**) avant tout run GPU :
   ```bash
   pytest -q
   ```

## Running the Demo & Evaluation

* **Interface (CLI / Streamlit / Gradio) :**
  ```bash
  python -m src.app
  ```
  Affiche la réponse finale, la source (`local` ou `api`), les scores **EVSE** / **SE**, et les $M = 5$ réponses échantillonnées avec leurs probabilités.
* **Mini-évaluation TriviaQA (50 questions) :**
  ```bash
  python -m src.eval_triviaqa
  ```
  Calcule l'exact-match / alias recall, l'AUROC d'EVSE et de SE, et enregistre les résultats de cache dans `data/cache/` (exclu de Git).

## Hardware & Local Notes

* La configuration machine (profil Ollama local, wrapper CLI, overrides `systemd`) reste hors dépôt.
* Sur GPU à mémoire limitée (ex. 8 Go VRAM), libérer le modèle de chat/agent local (`ollama stop claude-local-16k`) avant les passes NLI (`microsoft/deberta-large-mnli`) si nécessaire.

## Generative AI Usage Statement

* **Tools / models used:** `<À compléter : ex. Claude Code via wrapper local claude-local, Gemini / Ollama local, modèle exact et taille>`
* **Purposes:** `<À compléter : ex. structuration du repo, rédaction de tests, débogage, relecture de documentation, compréhension de l'article>`
* **Verification:** Tous les calculs critiques (sanity check 1.83/2.20, routage, évaluation TriviaQA, déclaration finale) ont été vérifiés manuellement avant soumission.
