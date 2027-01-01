import json
from pathlib import Path

import pytest


@pytest.fixture
def fixtures_dir() -> Path:
    """Répertoire des fixtures statiques (hors data/cache/)."""
    return Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_record_v1(fixtures_dir: Path) -> dict:
    """Charge la fixture JSON du contrat v1.0 si présente, sinon un payload minimal."""
    path = fixtures_dir / "sample_record.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {
        "schema_version": "1.0",
        "question": "What is the capital of France?",
        "samples": [
            {"text": "Paris", "log_prob_sum": -0.2, "prob": 0.45},
            {"text": "Paris.", "log_prob_sum": -0.4, "prob": 0.30},
            {"text": "Lyon", "log_prob_sum": -1.4, "prob": 0.12},
            {"text": "Marseille", "log_prob_sum": -1.8, "prob": 0.08},
            {"text": "Unsure", "log_prob_sum": -2.3, "prob": 0.05},
        ],
    }


@pytest.fixture
def cache_dir(tmp_path: Path) -> Path:
    """Répertoire de cache isolé par test (évite de polluer data/cache/)."""
    d = tmp_path / "cache"
    d.mkdir()
    return d
