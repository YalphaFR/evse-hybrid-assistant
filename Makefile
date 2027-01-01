VENV ?= .venv
export PATH := $(CURDIR)/$(VENV)/bin:$(PATH)

.PHONY: help setup test lint format app quality check-deps sample-demo loc loc-stats

help:
	@echo "Cibles disponibles :"
	@echo "  make setup        Installe .venv et les dépendances [dev]"
	@echo "  make test         Lance les tests : unitaires, intégrations, end-to-end"
	@echo "  make lint         Vérifie le code avec ruff"
	@echo "  make format       Formate le code avec ruff"
	@echo "  make app          Lance l'interface Streamlit"
	@echo "  make quality      Lance le script de qualité (ruff + basedpyright)"
	@echo "  make check-deps   Inspecte les imports de src/ et tests/ pour aider à maintenir pyproject.toml."
	@echo "  make sample-demo  Teste le sampling local sur une question"
	@echo "  make loc          (Lines Of Code) Renvois la liste des langages utilisés pour coder le repo"
	@echo "  make loc-stats    (Lines Of Code Stats) Renvois les statistiques sur la liste des langages utilisés pour coder le repo"

setup:
	bash scripts/setup.sh

test:
	pytest

lint:
	ruff check src/ tests/

format:
	ruff format src/ tests/

app:
	streamlit run src/evse_hybrid_assistant/app.py

quality:
	bash scripts/check_quality.sh

check-deps:
	python scripts/sync_deps_check.py

sample-demo:
	evse-sample --question "What is the capital of France?" --profile qwen3_8b

loc:
	@tokei -s code

loc-stats:
	@tokei -o json | python -c 'import sys, json; d = json.load(sys.stdin); l = {k: v["code"] for k, v in d.items() if k != "Total" and v["code"] > 0}; t = sum(l.values()); print("\n".join(f"{k:<20} {v:>5} lignes ({v/t*100:5.1f}%)" for k, v in sorted(l.items(), key=lambda x: -x[1])))'
