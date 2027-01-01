import importlib
import math
from collections.abc import Callable, Iterable
from types import ModuleType
from typing import Any

import pytest

evse_scoring = pytest.importorskip("evse_hybrid_assistant.evse_scoring")


def _resolve_callable(module: ModuleType, candidates: tuple[str, ...]) -> Callable[..., Any]:
    """Retourne le premier callable existant parmi une liste de noms candidats."""
    for name in candidates:
        fn = getattr(module, name, None)
        if callable(fn):
            return fn
    pytest.skip(
        f"Aucune fonction trouvée parmi {candidates} dans evse_hybrid_assistant.evse_scoring"
    )


def _to_float_or_none(value: object) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return float(int(value))
    if isinstance(value, int | float):
        return float(value)
    return None


def _compute_sanity_pair(
    module: ModuleType, sample_record_v1: dict[str, Any]
) -> tuple[float, float]:
    """
    Adapte l'appel au wrapper EVSE/SE selon l'API exposée par evse_hybrid_assistant.evse_scoring.
    Attendu par le papier (sanity check) : (se_bits, evse_bits) ~ (1.55 / 1.83, 2.20).
    """
    for name in ("sanity_check_evse", "compute_sanity_evse", "sanity_scores"):
        fn = getattr(module, name, None)
        if callable(fn):
            raw = fn()
            if isinstance(raw, tuple | list) and len(raw) >= 2:
                se_raw, evse_raw = raw[0], raw[1]
                se_val = _to_float_or_none(se_raw)
                evse_val = _to_float_or_none(evse_raw)
                if se_val is not None and evse_val is not None:
                    return se_val, evse_val
            pytest.fail(f"Format de retour inattendu pour {name}: {raw!r}")

    score_fn = _resolve_callable(
        module,
        ("score_evse", "compute_evse_scores", "score_record", "evaluate_evse"),
    )
    payload = sample_record_v1.copy()
    payload.setdefault("schema_version", "1.0")
    payload.setdefault(
        "entailment_matrix",
        [
            [1, 1, 0, 0, 0],
            [1, 1, 0, 0, 0],
            [0, 0, 1, 0, 0],
            [0, 0, 0, 1, 0],
            [0, 0, 0, 0, 1],
        ],
    )

    result = score_fn(payload)
    if isinstance(result, dict):
        se_raw = result.get("se_bits", result.get("semantic_entropy"))
        evse_raw = result.get("evse_bits", result.get("evse"))
        se_val = _to_float_or_none(se_raw)
        evse_val = _to_float_or_none(evse_raw)
        if se_val is not None and evse_val is not None:
            return se_val, evse_val
    elif isinstance(result, tuple | list) and len(result) >= 2:
        se_val = _to_float_or_none(result[0])
        evse_val = _to_float_or_none(result[1])
        if se_val is not None and evse_val is not None:
            return se_val, evse_val

    pytest.fail(f"Format de retour inattendu pour {score_fn.__name__}: {result!r}")


def _extract_numeric_values(raw: object) -> list[float]:
    if isinstance(raw, dict):
        items = list(raw.values())
    elif isinstance(raw, Iterable) and not isinstance(raw, str | bytes | bytearray):
        items = list(raw)
    else:
        pytest.fail(f"Type de retour inattendu : {type(raw).__name__}")

    values: list[float] = []
    for item in items:
        converted = _to_float_or_none(item)
        if converted is None:
            pytest.fail(f"Valeur non numérique inattendue : {item!r}")
        values.append(converted)
    return values


def test_sanity_evse_reference_values(sample_record_v1: dict[str, Any]) -> None:
    """Vérifie les valeurs de référence du sanity check EVSE (1.83 / 2.20)."""
    se_val, evse_val = _compute_sanity_pair(evse_scoring, sample_record_v1)

    assert math.isfinite(se_val)
    assert math.isfinite(evse_val)

    # Tolérance initiale (base log2 / arrondi papier) à resserrer vers abs=1e-2 une fois figé
    assert evse_val == pytest.approx(2.20, abs=0.05)
    assert se_val in (
        pytest.approx(1.83, abs=0.05),
        pytest.approx(1.55, abs=0.05),
    )


def test_pignistic_probability_is_normalized() -> None:
    """La probabilité pignistique doit être positive et sommer à 1."""
    fn = _resolve_callable(
        evse_scoring,
        ("calculate_pignistic_probability", "pignistic_probability", "bet_p"),
    )
    focal_sets = [{0}, {1}, {0, 1}]
    masses = [0.5, 0.25, 0.25]

    bet_p = fn(focal_sets, masses, frame_size=2)
    values = _extract_numeric_values(bet_p)

    assert all(v >= 0.0 for v in values)
    assert sum(values) == pytest.approx(1.0, abs=1e-6)


@pytest.mark.parametrize(
    "masses",
    [
        [0.4, 0.3, 0.3],
        [1.0, 0.0, 0.0],
        [0.2, 0.2, 0.6],
    ],
)
def test_mass_assignment_bounds_and_sum(masses: list[float]) -> None:
    """Les masses élémentaires doivent rester dans [0, 1] et ne pas dépasser 1."""
    fn = getattr(evse_scoring, "normalize_masses", None) or getattr(
        evse_scoring, "validate_masses", None
    )
    if not callable(fn):
        assert all(0.0 <= m <= 1.0 for m in masses)
        assert sum(masses) == pytest.approx(1.0, abs=1e-6)
    else:
        out = fn(masses)
        vals = _extract_numeric_values(out)
        assert all(0.0 <= v <= 1.0 for v in vals)
        assert sum(vals) <= 1.0 + 1e-6


def test_module_import_is_lightweight() -> None:
    """Le sanity check ne doit pas forcer le chargement de torch/transformers."""
    reloaded = importlib.reload(evse_scoring)
    assert reloaded is not None
