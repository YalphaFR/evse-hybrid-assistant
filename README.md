# evse-hybrid-assistant

Assistant hybride local / API sensible à l'incertitude, basé sur **Evidential Semantic Entropy (EVSE)** (*Kunitomo-Jacquin et al., EACL 2026*). Un LLM local génère $M = 5$ réponses courtes et leurs probabilités ; si l'incertitude (EVSE) dépasse un seuil, la question est escaladée vers un LLM externe via API.

## Project Structure

```
evse-hybrid-assistant/
├── .claude/
│   └── settings.json          # Garde-fous locaux partagés du repo
├── .github/
│   └── workflows/
│       └── ci.yml             # CI GitHub : pre-commit + sanity check pytest
├── .gitignore                 # Exclut .env, .claude/settings.local.json, caches, poids
├── .env.example               # Noms de variables sans secrets
├── .pre-commit-config.yaml    # Hooks pre-commit, ruff (hors vendor/) & commit-msg
├── CLAUDE.md                  # Consignes d'architecture & Git pour Claude Code
├── pyproject.toml             # Config centralisée ruff & pytest (hors vendor/)
├── README.md                  # Setup, démo + déclaration d'usage IA générative
├── requirements.txt
├── scripts/
│   └── setup.sh               # Onboarding rapide (venv, deps, hooks Git, .env)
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

* **Members:**

  * `NAISSANS Clément` — Local & log-probs + sanity check EVSE (1.83 / 2.20)
  * `<NOM Prénom>` — Routage & appel API
  * `<NOM Prénom>` — Interface (CLI / Streamlit / Gradio)
  * `<NOM Prénom>` — Évaluation TriviaQA, rapport & démo

* **Reference implementation:** `lucieK-J/EvidentialSemanticEntropy` (étapes 2–5 adaptées dans `vendor/`, voir `vendor/UPSTREAM_NOTES.md`)

## Setup & Installation

### Option rapide (recommandée sous Linux / WSL / macOS)

```
chmod +x scripts/setup.sh
./scripts/setup.sh
source .venv/bin/activate

```

Ce script crée `.venv`, installe `requirements.txt` ainsi que `pre-commit`, `ruff` et `pytest`, active les hooks Git (`pre-commit` et `commit-msg`), et copie `.env.example` vers `.env` si absent.

### Option manuelle

1. Créer l'environnement Python et installer les dépendances :

   ```
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   pip install pre-commit ruff pytest

   ```

2. Activer les hooks Git locaux (linter `ruff` + format *Conventional Commits*) :

   ```
   pre-commit install --install-hooks --hook-type pre-commit --hook-type commit-msg

   ```

3. Configurer les variables d'environnement (sans committer de secrets) :

   ```
   cp .env.example .env
   # Renseigner la clé API du modèle d'escalade et le seuil EVSE

   ```

4. Vérifier le *sanity check* EVSE/SE (attendu : **1.83** et **2.20**) avant tout run GPU :

   ```
   pytest -q

   ```

## Git Workflow & Quality Checks

* **Commits :** format *Conventional Commits* imposé (`type(scope): description`, ex. `feat(scoring): add EVSE wrapper`, `test(evse): verify 1.83 and 2.20 scores`). Ne pas utiliser `git commit --no-verify`.

* **Linter :** `ruff` (avec exclusion de `vendor/` pour préserver le code tiers intact).

  ```
  pre-commit run --all-files

  ```

* **CI GitHub :** chaque `push` sur `main` et chaque Pull Request déclenche `.github/workflows/ci.yml` (`pre-commit` + `pytest -q tests/test_sanity_evse.py`).

## Running the Demo & Evaluation

* **Interface (CLI / Streamlit / Gradio) :**

  ```
  python -m src.app

  ```

  Affiche la réponse finale, la source (`local` ou `api`), les scores **EVSE** / **SE**, et les $M = 5$ réponses échantillonnées avec leurs probabilités.

* **Mini-évaluation TriviaQA (50 questions) :**

  ```
  python -m src.eval_triviaqa

  ```

  Calcule l'exact-match / alias recall, l'AUROC d'EVSE et de SE, et enregistre les résultats de cache dans `data/cache/` (exclu de Git).

## Hardware & Local Notes

* La configuration machine (profil Ollama local, wrapper CLI, overrides `systemd`, `.claude/settings.local.json`) reste hors dépôt.

* Sur GPU à mémoire limitée (ex. 8 Go VRAM), libérer le modèle de chat/agent local (`ollama stop claude-local-16k`) avant les passes NLI (`microsoft/deberta-large-mnli`) si nécessaire.

## Generative AI Usage Statement

* **Tools / models used:** `<À compléter : ex. Claude Code via wrapper local claude-local, Gemini / Ollama local, modèle exact et taille>`

* **Purposes:** `<À compléter : ex. structuration du repo, rédaction de tests, débogage, relecture de documentation, compréhension de l'article>`

* **Verification:** Tous les calculs critiques (sanity check 1.83/2.20, routage, évaluation TriviaQA, déclaration finale) ont été vérifiés manuellement avant soumission.
