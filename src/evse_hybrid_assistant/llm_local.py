#!/usr/bin/env python3
"""Step 1 — Sampling M short answers + log-probs from a local Ollama model."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import time
import tomllib
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any


def find_repo_root(start: Path | None = None) -> Path:
    """Locate repository root by walking up to pyproject.toml or .git."""
    current = (start or Path(__file__)).resolve()
    if current.is_file():
        current = current.parent
    for candidate in (current, *current.parents):
        if (candidate / "pyproject.toml").exists() or (candidate / ".git").exists():
            return candidate
    return current


REPO_ROOT = find_repo_root()
DEFAULT_CONFIG_DIR = REPO_ROOT / "config"
DEFAULT_BASE_CONFIG = DEFAULT_CONFIG_DIR / "base.toml"
DEFAULT_SYSTEM_PROMPT = "Answer the following question as briefly as possible."

ChatCompletionFetcher = Callable[..., dict[str, Any]]


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(
    *,
    base_config_path: Path = DEFAULT_BASE_CONFIG,
    profile: str | None = None,
    config_path: Path | None = None,
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    cfg: dict[str, Any] = {}

    if base_config_path.exists():
        cfg = _deep_merge(cfg, tomllib.loads(base_config_path.read_text(encoding="utf-8")))

    profile_path: Path | None = None
    if config_path is not None:
        profile_path = config_path if config_path.is_absolute() else repo_root / config_path
    elif profile:
        candidate = base_config_path.parent / f"{profile}.toml"
        if candidate.exists():
            profile_path = candidate

    if profile_path is not None and profile_path.exists():
        cfg = _deep_merge(cfg, tomllib.loads(profile_path.read_text(encoding="utf-8")))

    return cfg


def resolve_repo_path(path_value: str | Path, *, repo_root: Path = REPO_ROOT) -> Path:
    path = Path(path_value)
    return path if path.is_absolute() else repo_root / path


def call_ollama_chat_completion(
    question: str,
    *,
    system_prompt: str = DEFAULT_SYSTEM_PROMPT,
    base_url: str = "http://127.0.0.1:11434",
    model: str = "qwen3:8b",
    temperature: float = 0.7,
    max_tokens: int = 32,
    top_logprobs: int = 3,
    reasoning_effort: str | None = "none",
    timeout_s: int = 120,
) -> dict[str, Any]:
    url = f"{base_url.rstrip('/')}/v1/chat/completions"
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "logprobs": True,
        "top_logprobs": top_logprobs,
    }
    if reasoning_effort:
        payload["reasoning_effort"] = reasoning_effort

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Ollama HTTP {exc.code}: {body}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise RuntimeError(f"Ollama unreachable at {url}: {exc}") from exc


def _safe_exp(log_prob_sum: float | None) -> float:
    if log_prob_sum is None or not math.isfinite(log_prob_sum):
        return 0.0
    if log_prob_sum < -745.0:
        return 0.0
    return min(1.0, math.exp(log_prob_sum))


def parse_sample(raw_response: dict[str, Any], sample_idx: int, latency_s: float) -> dict[str, Any]:
    choices = raw_response.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ValueError("Invalid Ollama response: missing non-empty 'choices'.")

    choice = choices[0]
    message = choice.get("message") or {}
    content = (message.get("content") or "").strip()
    reasoning = message.get("reasoning")
    finish_reason = choice.get("finish_reason")

    lp_content = ((choice.get("logprobs") or {}).get("content")) or []
    tokens: list[str] = []
    token_logprobs: list[float] = []

    for item in lp_content:
        if not isinstance(item, dict):
            continue
        lp = item.get("logprob")
        if lp is not None and math.isfinite(float(lp)):
            tokens.append(str(item.get("token", "")))
            token_logprobs.append(float(lp))

    log_prob_sum = sum(token_logprobs) if token_logprobs else None
    # Note: Ollama does not always expose an explicit EOS token in logprobs.content.
    prob = _safe_exp(log_prob_sum)

    return {
        "sample_idx": sample_idx,
        "answer": content,
        "finish_reason": finish_reason,
        "has_reasoning": bool(reasoning),
        "tokens": tokens,
        "token_logprobs": token_logprobs,
        "log_prob_sum": log_prob_sum,
        "prob": prob,
        "latency_s": round(max(0.0, latency_s), 3),
        "usage": raw_response.get("usage", {}),
    }


def make_qid(question: str, model: str, explicit_id: str | None = None) -> str:
    if explicit_id:
        return explicit_id
    digest = hashlib.sha1(f"{model}::{question.strip()}".encode()).hexdigest()[:12]
    return digest


def _cache_key(
    *,
    qid: str,
    model: str,
    system_prompt: str,
    m: int,
    temperature: float,
    max_tokens: int,
    reasoning_effort: str | None,
) -> str:
    payload = json.dumps(
        {
            "qid": qid,
            "model": model,
            "system_prompt": system_prompt,
            "m": m,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "reasoning_effort": reasoning_effort,
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    suffix = hashlib.sha1(payload.encode("utf-8")).hexdigest()[:8]
    return f"{qid}_{suffix}"


def sample_question(
    question: str,
    *,
    qid: str | None = None,
    profile: str | None = "qwen3_8b",
    config_path: Path | None = None,
    base_config_path: Path = DEFAULT_BASE_CONFIG,
    repo_root: Path = REPO_ROOT,
    m: int | None = None,
    model: str | None = None,
    base_url: str | None = None,
    system_prompt: str | None = None,
    temperature: float | None = None,
    max_tokens: int | None = None,
    top_logprobs: int | None = None,
    reasoning_effort: str | None = None,
    timeout_s: int | None = None,
    cache_dir: Path | None = None,
    force: bool = False,
    fetcher: ChatCompletionFetcher = call_ollama_chat_completion,
) -> dict[str, Any]:
    cfg = load_config(
        base_config_path=base_config_path,
        profile=profile,
        config_path=config_path,
        repo_root=repo_root,
    )
    paths_cfg = cfg.get("paths", {})
    local_cfg = cfg.get("local_llm", {})
    sampling_cfg = cfg.get("sampling", {})

    resolved_backend = local_cfg.get("backend", "ollama_openai_compat")
    resolved_model = model or os.getenv("OLLAMA_MODEL") or local_cfg.get("model", "qwen3:8b")
    resolved_base_url = (
        base_url
        or os.getenv("OLLAMA_BASE_URL")
        or local_cfg.get("base_url", "http://127.0.0.1:11434")
    )
    resolved_prompt = system_prompt or local_cfg.get("system_prompt", DEFAULT_SYSTEM_PROMPT)
    resolved_reasoning = (
        reasoning_effort
        if reasoning_effort is not None
        else local_cfg.get("reasoning_effort", "none")
    )
    resolved_temp = (
        temperature if temperature is not None else float(sampling_cfg.get("temperature", 0.7))
    )
    resolved_max_tokens = (
        max_tokens if max_tokens is not None else int(sampling_cfg.get("max_tokens", 32))
    )
    resolved_top_lp = (
        top_logprobs if top_logprobs is not None else int(local_cfg.get("top_logprobs", 3))
    )
    resolved_timeout = timeout_s if timeout_s is not None else int(local_cfg.get("timeout_s", 120))
    resolved_m = m if m is not None else int(sampling_cfg.get("m", 5))
    if resolved_m <= 0:
        raise ValueError("m must be a positive integer.")
    resolved_eos = bool(sampling_cfg.get("eos_explicit_in_logprobs", False))

    resolved_cache_dir = (
        resolve_repo_path(cache_dir, repo_root=repo_root)
        if cache_dir is not None
        else resolve_repo_path(paths_cfg.get("cache_dir", "data/cache"), repo_root=repo_root)
    )

    resolved_qid = make_qid(question, resolved_model, qid)
    model_slug = resolved_model.replace(":", "_").replace("/", "_")
    cache_subdir = resolved_cache_dir / model_slug
    cache_subdir.mkdir(parents=True, exist_ok=True)
    cache_key = _cache_key(
        qid=resolved_qid,
        model=resolved_model,
        system_prompt=resolved_prompt,
        m=resolved_m,
        temperature=resolved_temp,
        max_tokens=resolved_max_tokens,
        reasoning_effort=resolved_reasoning,
    )
    cache_path = cache_subdir / f"{cache_key}.json"

    if cache_path.exists() and not force:
        return json.loads(cache_path.read_text(encoding="utf-8"))

    samples: list[dict[str, Any]] = []
    for idx in range(resolved_m):
        t0 = time.perf_counter()
        raw = fetcher(
            question,
            system_prompt=resolved_prompt,
            base_url=resolved_base_url,
            model=resolved_model,
            temperature=resolved_temp,
            max_tokens=resolved_max_tokens,
            top_logprobs=resolved_top_lp,
            reasoning_effort=resolved_reasoning,
            timeout_s=resolved_timeout,
        )
        latency_s = time.perf_counter() - t0
        samples.append(parse_sample(raw, idx, latency_s))

    unique_best_prob: dict[str, float] = {}
    for s in samples:
        key = s["answer"].lower().strip()
        unique_best_prob[key] = max(unique_best_prob.get(key, 0.0), s["prob"])
    obs_mass_approx = sum(unique_best_prob.values())

    record = {
        "schema_version": "1.0",
        "id": resolved_qid,
        "question": question,
        "profile": profile or (str(config_path) if config_path else "base"),
        "backend": resolved_backend,
        "model": resolved_model,
        "system_prompt": resolved_prompt,
        "m": resolved_m,
        "temperature": resolved_temp,
        "max_tokens": resolved_max_tokens,
        "reasoning_effort": resolved_reasoning,
        "eos_explicit_in_logprobs": resolved_eos,
        "obs_mass_approx_dedup": round(obs_mass_approx, 6),
        "samples": samples,
    }

    cache_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return record


def load_questions(
    args: argparse.Namespace, *, repo_root: Path = REPO_ROOT
) -> list[tuple[str | None, str]]:
    if args.question:
        return [(args.qid, q) for q in args.question]

    if args.input_file:
        path = resolve_repo_path(args.input_file, repo_root=repo_root)
        items: list[tuple[str | None, str]] = []
        if path.suffix == ".jsonl":
            for line in path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                obj = json.loads(line)
                items.append((obj.get("id"), obj["question"]))
        else:
            data = json.loads(path.read_text(encoding="utf-8"))
            for i, obj in enumerate(data):
                items.append((obj.get("id", f"q_{i}"), obj["question"]))
        return items

    raise ValueError("Fournis --question ou --input-file.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Step 1: Sample M answers + log-probs from Ollama."
    )
    parser.add_argument("--question", action="append", help="Question à tester (répétable).")
    parser.add_argument("--qid", help="Identifiant optionnel (si une seule question).")
    parser.add_argument(
        "--input-file", help="Fichier .json ou .jsonl contenant des objets {'id', 'question'}."
    )
    parser.add_argument("--base-config", type=Path, default=DEFAULT_BASE_CONFIG)
    parser.add_argument(
        "--profile", default="qwen3_8b", help="Nom du profil dans config/ (ex. qwen3_8b)."
    )
    parser.add_argument(
        "--config", type=Path, default=None, help="Chemin explicite vers un TOML de profil."
    )
    parser.add_argument("--model", default=None)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--m", type=int, default=None)
    parser.add_argument("--temperature", type=float, default=None)
    parser.add_argument("--max-tokens", type=int, default=None)
    parser.add_argument("--top-logprobs", type=int, default=None)
    parser.add_argument("--reasoning-effort", default=None)
    parser.add_argument("--cache-dir", type=Path, default=None)
    parser.add_argument("--force", action="store_true", help="Ignore le cache et ré-échantillonne.")
    args = parser.parse_args()

    questions = load_questions(args)
    for qid, question in questions:
        record = sample_question(
            question,
            qid=qid,
            profile=args.profile,
            config_path=args.config,
            base_config_path=args.base_config,
            m=args.m,
            model=args.model,
            base_url=args.base_url,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            top_logprobs=args.top_logprobs,
            reasoning_effort=args.reasoning_effort,
            cache_dir=args.cache_dir,
            force=args.force,
        )
        answers = [
            f"{s['answer']!r} (p={s['prob']:.3f}, {s['finish_reason']})" for s in record["samples"]
        ]
        print(f"[{record['id']} | {record['model']}] {question}")
        print("  ->", " | ".join(answers))


if __name__ == "__main__":
    main()
