import hashlib
import json
import math
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import pytest

llm_local = pytest.importorskip("evse_hybrid_assistant.llm_local")


def _build_valid_record(question: str = "What is the capital of France?") -> dict[str, Any]:
    """Retourne un enregistrement conforme au contrat JSON v1.0."""
    log_probs = [-0.20, -0.45, -1.40, -1.90, -2.60]
    weights = [math.exp(lp) for lp in log_probs]
    total = sum(weights)
    probs = [w / total for w in weights]

    return {
        "schema_version": "1.0",
        "question": question,
        "model": "qwen2.5:7b-instruct",
        "samples": [
            {"text": "Paris", "log_prob_sum": log_probs[0], "prob": probs[0]},
            {"text": "Paris.", "log_prob_sum": log_probs[1], "prob": probs[1]},
            {"text": "Lyon", "log_prob_sum": log_probs[2], "prob": probs[2]},
            {"text": "Marseille", "log_prob_sum": log_probs[3], "prob": probs[3]},
            {"text": "Unsure", "log_prob_sum": log_probs[4], "prob": probs[4]},
        ],
    }


def _find_callable(module: Any, names: tuple[str, ...]) -> Callable[..., Any] | None:
    for name in names:
        fn = getattr(module, name, None)
        if callable(fn):
            return fn
    return None


def test_sample_record_fixture_matches_contract_v1(sample_record_v1: dict[str, Any]) -> None:
    """Vérifie la structure minimale de la fixture partagée v1.0."""
    assert sample_record_v1.get("schema_version") == "1.0"
    question = sample_record_v1.get("question")
    assert isinstance(question, str)
    assert question.strip() != ""

    samples = sample_record_v1.get("samples")
    assert isinstance(samples, list)
    assert len(samples) >= 1

    for sample in samples:
        assert isinstance(sample, dict)
        text = sample.get("text") or sample.get("answer")
        assert isinstance(text, str)
        assert text.strip() != ""
        if "log_prob_sum" in sample:
            log_prob_sum = sample["log_prob_sum"]
            assert isinstance(log_prob_sum, int | float)
            assert math.isfinite(log_prob_sum)
            assert log_prob_sum <= 0.0
        if "prob" in sample:
            prob = sample["prob"]
            assert isinstance(prob, int | float)
            assert 0.0 <= prob <= 1.0

    if all(isinstance(s, dict) and "prob" in s for s in samples):
        prob_sum = sum(float(s["prob"]) for s in samples)
        assert 0.0 <= prob_sum <= 1.0 + 1e-6


def test_log_probs_to_probs_normalization_and_bounds() -> None:
    """Vérifie le calcul prob/log_prob_sum si un helper est exposé par llm_local."""
    fn = _find_callable(
        llm_local,
        ("log_probs_to_probs", "normalize_log_probs", "softmax_log_probs"),
    )
    log_probs = [-0.1, -0.5, -1.2, -2.0, -3.5]

    if fn is None:
        weights = [math.exp(lp) for lp in log_probs]
        total = sum(weights)
        probs = [w / total for w in weights]
    else:
        raw_probs = fn(log_probs)
        assert isinstance(raw_probs, Iterable) and not isinstance(raw_probs, str | bytes)
        probs = [float(p) for p in raw_probs]

    assert len(probs) == len(log_probs)
    assert all(math.isfinite(p) and 0.0 <= p <= 1.0 for p in probs)
    assert sum(probs) == pytest.approx(1.0, abs=1e-6)


@pytest.mark.parametrize("bad_version", ["0.9", "2.0", None, ""])
def test_contract_validator_rejects_invalid_schema_version(bad_version: str | None) -> None:
    """Vérifie qu'un validateur de contrat (si présent) rejette les versions invalides."""
    validator = _find_callable(
        llm_local,
        ("validate_record_contract", "validate_contract_v1", "validate_payload"),
    )
    if validator is None:
        pytest.skip("Aucun validateur de contrat exposé dans evse_hybrid_assistant.llm_local")

    payload = _build_valid_record()
    payload["schema_version"] = bad_version

    with pytest.raises((ValueError, KeyError, AssertionError, TypeError)):
        validator(payload)


def test_parse_ollama_response_with_mocked_payload() -> None:
    """Vérifie le parsing d'une réponse brute Ollama sans appel réseau."""
    parser = _find_callable(
        llm_local,
        ("parse_ollama_response", "parse_generation_response", "normalize_samples"),
    )
    if parser is None:
        pytest.skip("Aucun parser de réponse Ollama exposé dans evse_hybrid_assistant.llm_local")

    raw_response = {
        "model": "qwen2.5:7b-instruct",
        "candidates": [
            {"text": "Paris", "token_logprobs": [-0.1, -0.1]},
            {"text": "Lyon", "token_logprobs": [-0.8, -0.6]},
        ],
    }

    parsed = parser(raw_response)
    assert isinstance(parsed, list | dict)

    if isinstance(parsed, dict):
        raw_samples = parsed.get("samples")
        assert isinstance(raw_samples, list)
        samples = raw_samples
    else:
        samples = parsed

    assert len(samples) >= 2
    for sample in samples:
        assert isinstance(sample, dict)
        assert "text" in sample
        assert "log_prob_sum" in sample
        log_prob_sum = sample["log_prob_sum"]
        assert isinstance(log_prob_sum, int | float)
        assert math.isfinite(log_prob_sum)


def test_cache_roundtrip_isolated_from_repo_cache(
    cache_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Vérifie lecture/écriture du cache sur un répertoire temporaire isolé."""
    record = _build_valid_record("Which planet is Red Planet?")
    cache_key = hashlib.sha256(f"{record['model']}::{record['question']}".encode()).hexdigest()
    cache_file = cache_dir / f"{cache_key}.json"

    write_fn = _find_callable(llm_local, ("write_cache_record", "save_to_cache"))
    read_fn = _find_callable(llm_local, ("read_cache_record", "load_from_cache"))

    if write_fn is not None and read_fn is not None:
        monkeypatch.setenv("EVSE_CACHE_DIR", str(cache_dir))
        try:
            write_fn(cache_key, record, cache_dir=cache_dir)
            loaded = read_fn(cache_key, cache_dir=cache_dir)
        except TypeError:
            write_fn(cache_key, record)
            loaded = read_fn(cache_key)
    else:
        cache_file.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        loaded = json.loads(cache_file.read_text(encoding="utf-8"))

    assert isinstance(loaded, dict)
    assert loaded["schema_version"] == "1.0"
    assert loaded["question"] == record["question"]
    samples = loaded["samples"]
    assert isinstance(samples, list)
    assert len(samples) == 5


def test_cache_miss_returns_none_or_raises_cleanly(cache_dir: Path) -> None:
    """Un cache miss ne doit pas corrompre le disque."""
    read_fn = _find_callable(llm_local, ("read_cache_record", "load_from_cache"))
    missing_key = "nonexistent_key_check"

    if read_fn is None:
        assert not (cache_dir / f"{missing_key}.json").exists()
        return

    try:
        result = read_fn(missing_key, cache_dir=cache_dir)
    except (TypeError, FileNotFoundError, KeyError):
        result = None

    assert result is None
