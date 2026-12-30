# CLAUDE.md — `evse-hybrid-assistant`

Index court des invariants non évidents pour Claude Code (EVSE, EACL 2026). Références de vérité : `README.md` (setup/démo/déclaration IA), `pyproject.toml` (config `ruff` & `pytest`), `.pre-commit-config.yaml` & `.github/workflows/ci.yml` (hooks & CI), `vendor/UPSTREAM_NOTES.md` (code tiers).

## Frontières & invariants
- **`vendor/` gelé :** ne pas reformater, refactorer ni modifier sans demande explicite ; documenter toute exception dans `vendor/UPSTREAM_NOTES.md`.
- **Point d'entrée unique :** `src/evse_scoring.py` isole le reste de `src/` des appels à `vendor/`.
- **Validation avant GPU :** `ruff check .` et `pytest -q` (`tests/test_sanity_evse.py` → **1.83** / **2.20**) doivent passer avant tout chargement NLI/LLM.
- **8 Go VRAM :** ne pas garder le LLM local et `microsoft/deberta-large-mnli` chargés en même temps (ex. `ollama stop` avant NLI).
- **Hygiène Git & docs :** *Conventional Commits* sans `--no-verify` ni modif de `.git/hooks/*` ; pas de `git push` sans accord ; ne jamais committer `.env`, `.claude/settings.local.json`, secrets, poids ou `data/cache/` ; préserver `Generative AI Usage Statement` dans `README.md`.

## Mise à jour de ce fichier
Ne modifier que sur demande explicite (changement de frontière ou règle manquante confirmée) ; diffs courts et revus.
