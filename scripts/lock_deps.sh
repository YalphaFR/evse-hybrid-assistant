#!/usr/bin/env bash
set -euo pipefail

.venv/bin/pip freeze --exclude-editable > requirements.txt
echo "requirements.txt mis à jour."
