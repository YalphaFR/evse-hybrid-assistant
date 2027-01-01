#!/usr/bin/env bash
set -euo pipefail

# Se place toujours à la racine du dépôt, peu importe d'où le script est lancé
cd "$(dirname "$0")/.."

echo "=== Setup evse-hybrid-assistant ==="

INSTALL_ML=0
for arg in "$@"; do
    case "$arg" in
        --ml)
            INSTALL_ML=1
            ;;
        -h|--help)
            echo "Usage: ./setup.sh [--ml]"
            echo "  --ml   Installe aussi l'extra optionnel [ml] défini dans pyproject.toml"
            exit 0
            ;;
        *)
            echo "Option inconnue : $arg"
            exit 1
            ;;
    esac
done

# 1. Vérifier la présence de Python 3
if ! command -v python3 >/dev/null 2>&1; then
    echo "Erreur : python3 n'est pas installé."
    exit 1
fi

# 2. Créer le virtualenv .venv s'il n'existe pas
if [ ! -d ".venv" ]; then
    echo "→ Création de l'environnement virtuel .venv..."
    python3 -m venv .venv
else
    echo "→ .venv existe déjà."
fi

VENV_PY=".venv/bin/python"
VENV_PRECOMMIT=".venv/bin/pre-commit"

# 3. Installer le projet et les dépendances depuis pyproject.toml
echo "→ Installation des dépendances depuis pyproject.toml..."
"$VENV_PY" -m pip install --upgrade pip
if [ "$INSTALL_ML" -eq 1 ]; then
    "$VENV_PY" -m pip install --no-build-isolation -e ".[dev,ml]"
else
    "$VENV_PY" -m pip install --no-build-isolation -e ".[dev]"
fi

# 4. Installer les hooks Git (pre-commit + commit-msg)
if [ -f ".pre-commit-config.yaml" ]; then
    echo "→ Installation des hooks Git (pre-commit & commit-msg)..."
    if [ -x "$VENV_PRECOMMIT" ]; then
        "$VENV_PRECOMMIT" install --install-hooks --hook-type pre-commit --hook-type commit-msg
    elif command -v pre-commit >/dev/null 2>&1; then
        pre-commit install --install-hooks --hook-type pre-commit --hook-type commit-msg
    else
        echo "Attention : pre-commit introuvable, étape ignorée."
    fi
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
