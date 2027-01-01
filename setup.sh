#!/usr/bin/env bash
set -euo pipefail

echo "=== Setup evse-hybrid-assistant ==="

# 1. Vérifier la présence de Python 3
if ! command -v python3 >/dev/null 2>&1; then
    echo "Erreur : python3 n'est pas installé."
    exit 1
fi

# 2. Créer et activer le virtualenv .venv s'il n'existe pas
if [ ! -d ".venv" ]; then
    echo "→ Création de l'environnement virtuel .venv..."
    python3 -m venv .venv
else
    echo "→ .venv existe déjà."
fi

# shellcheck disable=SC1091
source .venv/bin/activate

# 3. Mettre à jour pip et installer les dépendances + outils dev
echo "→ Installation des dépendances..."
python3 -m pip install --upgrade pip
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
else
    echo "Attention : requirements.txt introuvable, étape ignorée."
fi
pip install --no-build-isolation -e ".[dev]"

# 4. Installer les hooks Git (pre-commit + commit-msg)
if [ -f ".pre-commit-config.yaml" ]; then
    echo "→ Installation des hooks Git (pre-commit & commit-msg)..."
    pre-commit install --install-hooks --hook-type pre-commit --hook-type commit-msg
else
    echo "Attention : .pre-commit-config.yaml introuvable, étape ignorée."
fi

# 5. Préparer le fichier .env à partir de .env.example
if [ -f ".env.example" ] && [ ! -f ".env" ]; then
    echo "→ Création de .env à partir de .env.example..."
    cp .env.example .env
elif [ -f ".env" ]; then
    echo "→ .env existe déjà."
fi

echo ""
echo "Setup terminé ! Active l'environnement avec : source .venv/bin/activate"
