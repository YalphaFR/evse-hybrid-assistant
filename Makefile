VENV ?= .venv
export PATH := $(CURDIR)/$(VENV)/bin:$(PATH)

.PHONY: help setup test lint format app quality check-deps sample-demo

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
