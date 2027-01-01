# AGENTS.md — `evse-hybrid-assistant`

Index court des invariants non évidents pour les agents IA (EVSE, EACL 2026). Références de vérité : `README.md` (setup/tests/démo/déclaration IA), `docs/schema_contract.json` (contrat JSON v1.0), `pyproject.toml` (config `ruff` & `pytest`), `.pre-commit-config.yaml` & `.github/workflows/ci.yml` (hooks & CI), `vendor/UPSTREAM_NOTES.md` (code tiers).

## Frontières & invariants
- **`vendor/` gelé :** ne pas reformater, refactorer ni modifier sans demande explicite ; documenter toute exception dans `vendor/UPSTREAM_NOTES.md`.
- **Point d'entrée unique :** `src/evse_scoring.py` isole le reste de `src/` des appels à `vendor/`.
- **Contrat JSON partagé :** respecter `schema_version: "1.0"` (`docs/schema_contract.json`) entre `llm_local.py`, `evse_scoring.py` et `router.py` ; ne jamais placer de fixture dans `data/cache/`.
- **Validation & tests avant GPU :** `ruff check .` et `pytest -m "not integration" -q` (incluant `tests/test_sanity_evse.py` → **1.83** / **2.20**) doivent passer avant tout commit ou chargement NLI/LLM. Marquer tout test lourd (Ollama, DeBERTa, API) avec `@pytest.mark.integration`.
- **8 Go VRAM :** ne pas garder le LLM local et `microsoft/deberta-large-mnli` chargés en même temps (ex. `ollama stop` avant NLI).
- **Hygiène Git & docs :** *Conventional Commits* sans `--no-verify` ni modif de `.git/hooks/*` ; pas de `git push` sans accord ; ne jamais committer `.env`, `.claude/settings.local.json`, secrets, poids ou `data/cache/` ; préserver `Generative AI Usage Statement` dans `README.md`.

## Mise à jour de ce fichier
Ne modifier que sur demande explicite (changement de frontière ou règle manquante confirmée) ; diffs courts et revus.
