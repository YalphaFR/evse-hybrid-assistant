# evse-hybrid-assistant

Assistant hybride local / API sensible à l'incertitude, basé sur **Evidential Semantic Entropy (EVSE)** (*Kunitomo-Jacquin et al., EACL 2026*). Un LLM local génère $M = 5$ réponses courtes et leurs probabilités ; si l'incertitude (EVSE) dépasse un seuil, la question est escaladée vers un LLM externe via API.

## Project Structure

```text
evse-hybrid-assistant/
├── .claude/
│   └── settings.json                  # Garde-fous locaux partagés du repo
├── .github/
│   └── workflows/
│       └── ci.yml                     # CI GitHub : pre-commit, ruff & tests unitaires pytest
├── .gitignore                         # Exclut .env, .claude/settings.local.json, caches, poids
├── .env.example                       # Noms de variables sans secrets
├── .pre-commit-config.yaml            # Hooks pre-commit, ruff (hors vendor/) & commit-msg
├── CLAUDE.md                          # Consignes d'architecture & Git pour Claude Code
├── pyproject.toml                     # Source unique : packaging (src-layout), extras [ml]/[dev], ruff & pytest
├── README.md                          # Setup, tests, démo + déclaration d'usage IA générative
├── setup.sh                           # Onboarding rapide (venv, install pyproject.toml, hooks Git, .env)
├── scripts/
│   ├── check_quality.sh               # Orchestrateur local (audit imports, lint, tests)
│   ├── prepare_release_commit.sh      # Hygiène Git avant commit/release
│   └── sync_deps_check.py             # Audit des imports tiers vs pyproject.toml
├── docs/
│   ├── report.md                      # Rapport technique 2-3 pages
│   └── schema_contract.json           # Contrat JSON partagé (schema_version: "1.0")
├── vendor/                            # Code tiers : adaptation steps 2-5 de EvidentialSemanticEntropy
│   └── UPSTREAM_NOTES.md              # Commit/source, licence + modifications pour l'oral
├── src/
│   └── evse_hybrid_assistant/
│       ├── llm_local.py               # Génération M=5 + récupération log-probs + cache JSON
│       ├── evse_scoring.py            # Wrapper maison EVSE & SE (NliScorer + appelle vendor/)
│       ├── router.py                  # Seuil d'escalade vers l'API
│       ├── llm_api.py                 # Appel LLM haut niveau (uniquement si escalade)
│       ├── eval_triviaqa.py           # 50 questions, AUROC, choix du seuil, extensions
│       └── app.py                     # UI Streamlit / Gradio / CLI
├── data/
│   └── cache/                         # Ignoré par Git : réponses M=5 & probas sur disque
└── tests/
    ├── fixtures/
    │   └── sample_record.json         # Fixture JSON alignée sur le contrat v1.0
    ├── unit/
    │   ├── test_sanity_evse.py        # Vérifie 1.83 et 2.20 avant tout run GPU
    │   ├── test_llm_local_contract.py # Contrat JSON, parsing log-probs & lecture/écriture cache
    │   ├── test_evse_scoring.py       # Clustering, masses, SE/EVSE (mocks + @pytest.mark.integration)
    │   ├── test_router_and_api.py     # Seuils d'escalade, fallback/erreurs API, coût/latence
    │   ├── test_eval_triviaqa.py      # Alias recall, AUROC, courbes seuil/coût
    │   └── test_smoke_e2e.py          # Chaînage bout-en-bout sur fixture locale
```

## Team & Context

- **Course:** ESILV — Generative AI Final Project (`MESIIN594526`)
- **TD Group:** `CDOF3`
- **Scope:** Exigences 1–5 + **2 extensions obligatoires** (équipe de 4 étudiants, même groupe TD)
- **Members:**
  - `NAISSANS Clément` — Local & log-probs + sanity check EVSE (1.83 / 2.20) + socle tests unitaires
  - `<NOM Prénom>` — Routage & appel API + extension (ex. LLM juge vs string matching ou étude de $M$)
  - `<NOM Prénom>` — Interface (CLI / Streamlit / Gradio) + préparation scénario démo
  - `<NOM Prénom>` — Évaluation TriviaQA, rapport & démo + extension (ex. trade-off accuracy / coût selon le seuil)
- **Reference implementation:** `lucieK-J/EvidentialSemanticEntropy` (étapes 2–5 adaptées dans `vendor/`, voir `vendor/UPSTREAM_NOTES.md`)

## Setup & Installation

Le projet utilise un **src-layout** avec `pyproject.toml` comme source unique de vérité (`requirements.txt` a été retiré). Les dépendances lourdes d'inférence sont isolées dans l'extra optionnel `[ml]`, et les outils de qualité dans `[dev]`.

### Option rapide (recommandée sous Linux / WSL / macOS)

```bash
chmod +x setup.sh
./setup.sh
source .venv/bin/activate
```

Pour installer aussi les dépendances d'inférence / scoring (`torch`, `transformers`, `scipy`, etc.) :

```bash
./setup.sh --ml
source .venv/bin/activate
```

Ce script crée `.venv`, installe le paquet en mode éditable depuis `pyproject.toml` (`-e ".[dev]"` ou `-e ".[dev,ml]"` avec `--ml`), installe les hooks Git (`pre-commit` et `commit-msg`), et copie `.env.example` vers `.env` si absent.

### Option manuelle

1. Créer l'environnement Python et installer le projet en mode éditable :

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install --upgrade pip
   pip install --no-build-isolation -e ".[dev]"
   # Optionnel (GPU / NLI / évaluation locale) :
   # pip install --no-build-isolation -e ".[dev,ml]"
   ```

2. Activer les hooks Git locaux (linter `ruff` + format *Conventional Commits*) :

   ```bash
   pre-commit install --install-hooks --hook-type pre-commit --hook-type commit-msg
   ```

3. Configurer les variables d'environnement (sans committer de secrets) :

   ```bash
   cp .env.example .env
   # Renseigner la clé API du modèle d'escalade et le seuil EVSE
   ```

4. Vérifier le *sanity check* EVSE/SE (attendu : **1.83** et **2.20**) et les tests unitaires rapides avant tout run GPU :

   ```bash
   ./scripts/check_quality.sh
   ```

## Tests

La suite est découpée en tests unitaires rapides (sans réseau, Ollama ni DeBERTa) et tests d'intégration marqués `integration` (définis dans `pyproject.toml`) :

- **Pipeline qualité complet (imports, lint, tests rapides) :**

  ```bash
  ./scripts/check_quality.sh
  ```

- **Tests unitaires rapides (quotidien / CI) :**

  ```bash
  pytest -m "not integration" -q
  ```

- **Sanity check EVSE (référence papier : 1.83 / 2.20) :**

  ```bash
  pytest tests/unit/test_sanity_evse.py -q
  ```

- **Tests d'intégration (nécessitent Ollama, DeBERTa ou clés API) :**

  ```bash
  pytest -m integration -q
  ```

- **Couverture ponctuelle (sans alourdir la CI) :**

  ```bash
  coverage run -m pytest -m "not integration" -q
  coverage report -m --include="src/evse_hybrid_assistant/*"
  ```

Répartition indicative des responsabilités de test :
- `test_sanity_evse.py`, `test_llm_local_contract.py`, `test_evse_scoring.py` : pôle Local & EVSE
- `test_router_and_api.py` : pôle Routage & API
- `test_eval_triviaqa.py` & validation `test_smoke_e2e.py` : pôle Évaluation & Rapport (les helpers d'affichage/schéma UI restent couverts côté Interface)

## Git Workflow & Quality Checks

- **Commits :** format *Conventional Commits* imposé (`type(scope): description`, ex. `feat(scoring): add EVSE wrapper`, `test(evse): verify 1.83 and 2.20 scores`). Ne pas utiliser `git commit --no-verify`.
- **Linter & formatage :** `ruff` (avec exclusion de `vendor/` pour préserver le code tiers intact).

  ```bash
  ruff check .
  ruff format --check .
  pre-commit run --all-files
  ```

- **Audit des dépendances :** vérifie la cohérence des imports tiers avec `pyproject.toml`.

  ```bash
  python scripts/sync_deps_check.py
  ```

- **CI GitHub :** chaque `push` sur `main` et chaque Pull Request déclenche `.github/workflows/ci.yml` (installation via `pyproject.toml` `.[dev]`, `pre-commit`, `ruff check`/`format --check`, `pytest -q`).

## Running the Demo & Evaluation

- **Interface (CLI / Streamlit / Gradio) :**

  ```bash
  python -m evse_hybrid_assistant.app
  ```

  Affiche la réponse finale, la source (`local` ou `api`), les scores **EVSE** / **SE**, et les $M = 5$ réponses échantillonnées avec leurs probabilités.

- **Mini-évaluation TriviaQA (50 questions) :**

  ```bash
  python -m evse_hybrid_assistant.eval_triviaqa
  ```

  Calcule l'exact-match / alias recall, l'AUROC d'EVSE et de SE, et enregistre les résultats de cache dans `data/cache/` (exclu de Git).

## Hardware & Local Notes

- La configuration machine (profil Ollama local, wrapper CLI, overrides `systemd`, `.claude/settings.local.json`) reste hors dépôt.
- Sur GPU à mémoire limitée (ex. 8 Go VRAM), libérer le modèle de chat/agent local (`ollama stop claude-local-16k`) avant les passes NLI (`microsoft/deberta-large-mnli`) si nécessaire.

## Generative AI Usage Statement

- **Tools / models used:** `<À compléter : ex. Claude Code via wrapper local claude-local, Gemini / Ollama local, modèle exact et taille>`
- **Purposes:** `<À compléter : ex. structuration du repo, rédaction de tests, débogage, relecture de documentation, compréhension de l'article>`
- **Verification:** Tous les calculs critiques (sanity check 1.83/2.20, routage, évaluation TriviaQA, déclaration finale) ont été vérifiés manuellement avant soumission.
