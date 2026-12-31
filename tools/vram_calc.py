#!/usr/bin/env python3
"""GPU VRAM estimator for self-hosted LLM deployments (Ollama, vLLM, llama.cpp).

Uses approximate bytes-per-parameter presets for weights and either:
- Exact GQA KV-cache math when --layers, --kv-heads, and --head-dim are given.
- A rough size-scaled heuristic otherwise (documented in the output).
"""

from __future__ import annotations

import argparse
import json
import sys

BYTES_PER_PARAM: dict[str, float] = {
    "fp16": 2.00,
    "bf16": 2.00,
    "q8_0": 1.05,
    "q6_k": 0.82,
    "q5_k_m": 0.72,
    "q4_k_m": 0.60,
    "q4_0": 0.55,
    "q3_k_m": 0.48,
}

KV_BYTES_PER_ELEMENT: dict[str, float] = {
    "fp16": 2.0,
    "q8_0": 1.0,
}

GPU_TIERS_GB = (8, 12, 16, 24, 48, 80)

GIB = 1024 ** 3


def estimate_kv_cache_gb(
    params_b: float,
    context_length: int,
    kv_dtype: str = "fp16",
    layers: int | None = None,
    kv_heads: int | None = None,
    head_dim: int | None = None,
) -> tuple[float, str]:
    """Estimate KV cache memory in GiB and return (size_gb, mode)."""
    if kv_dtype not in KV_BYTES_PER_ELEMENT:
        supported = ", ".join(sorted(KV_BYTES_PER_ELEMENT))
        raise ValueError(f"Unsupported kv_dtype '{kv_dtype}'. Choose from: {supported}")

    elem_bytes = KV_BYTES_PER_ELEMENT[kv_dtype]
    arch_values = (layers, kv_heads, head_dim)
    if any(v is not None for v in arch_values):
        if not all(v is not None and v > 0 for v in arch_values):
            raise ValueError("Provide positive --layers, --kv-heads, and --head-dim together.")
        assert layers is not None and kv_heads is not None and head_dim is not None
        # 2 tensors (K and V) per token per layer.
        kv_bytes = 2 * layers * kv_heads * head_dim * context_length * elem_bytes
        return kv_bytes / GIB, "exact_gqa"

    # Rough heuristic when architecture parameters are unknown:
    # approximates ~0.0625 GiB per 1B params per 4096 tokens in fp16 (scaled for GQA models).
    base_per_b_at_4k = 0.0625 * (elem_bytes / 2.0)
    kv_gb = params_b * base_per_b_at_4k * (context_length / 4096.0)
    return kv_gb, "heuristic"


def estimate_vram(
    params_b: float,
    quant: str = "q4_k_m",
    context_length: int = 4096,
    kv_dtype: str = "fp16",
    overhead_gb: float = 0.8,
    layers: int | None = None,
    kv_heads: int | None = None,
    head_dim: int | None = None,
) -> dict[str, object]:
    """Calculate estimated VRAM breakdown and GPU tier compatibility."""
    if params_b <= 0:
        raise ValueError("params_b must be greater than 0.")
    if context_length <= 0:
        raise ValueError("context_length must be greater than 0.")
    if overhead_gb < 0:
        raise ValueError("overhead_gb cannot be negative.")

    q_key = quant.strip().lower()
    if q_key not in BYTES_PER_PARAM:
        supported = ", ".join(BYTES_PER_PARAM)
        raise ValueError(f"Unsupported quant '{quant}'. Choose from: {supported}")

    kv_key = kv_dtype.strip().lower()
    # Decimal billions * bytes per param converted to GiB (using 1e9 / 1024^3).
    weights_gb = (params_b * 1_000_000_000 * BYTES_PER_PARAM[q_key]) / GIB
    kv_cache_gb, kv_mode = estimate_kv_cache_gb(
        params_b=params_b,
        context_length=context_length,
        kv_dtype=kv_key,
        layers=layers,
        kv_heads=kv_heads,
        head_dim=head_dim,
    )
    total_gb = weights_gb + kv_cache_gb + overhead_gb
    fits_gpus = [tier for tier in GPU_TIERS_GB if tier >= total_gb]

    return {
        "params_b": params_b,
        "quant": q_key,
        "context_length": context_length,
        "kv_dtype": kv_key,
        "kv_mode": kv_mode,
        "weights_gb": round(weights_gb, 2),
        "kv_cache_gb": round(kv_cache_gb, 2),
        "overhead_gb": round(overhead_gb, 2),
        "total_gb": round(total_gb, 2),
        "fits_gpus": fits_gpus,
    }


def _format_text(data: dict[str, object]) -> str:
    fits = data["fits_gpus"]
    assert isinstance(fits, list)
    fit_text = ", ".join(f"{tier} GB" for tier in fits) if fits else "multi-GPU required (>80 GB)"
    return "\n".join(
        [
            f"Model: {data['params_b']}B ({data['quant']}), ctx={data['context_length']}, kv={data['kv_dtype']} ({data['kv_mode']})",
            f"  Weights:   {data['weights_gb']:>6.2f} GiB",
            f"  KV cache:  {data['kv_cache_gb']:>6.2f} GiB",
            f"  Overhead:  {data['overhead_gb']:>6.2f} GiB",
            f"  Total:     {data['total_gb']:>6.2f} GiB",
            f"Fits single GPU: {fit_text}",
        ]
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Estimate GPU VRAM usage for self-hosted LLMs."
    )
    parser.add_argument(
        "--params",
        type=float,
        required=True,
        help="Model parameter count in billions (e.g. 8, 14, 70).",
    )
    parser.add_argument(
        "--quant",
        default="q4_k_m",
        choices=list(BYTES_PER_PARAM),
        help="Weight quantization preset (default: q4_k_m).",
    )
    parser.add_argument(
        "--ctx",
        type=int,
        default=4096,
        help="Context length in tokens (default: 4096).",
    )
    parser.add_argument(
        "--kv-dtype",
        default="fp16",
        choices=list(KV_BYTES_PER_ELEMENT),
        help="KV cache precision (default: fp16).",
    )
    parser.add_argument(
        "--layers",
        type=int,
        default=None,
        help="Optional transformer layer count for exact GQA KV cache math.",
    )
    parser.add_argument(
        "--kv-heads",
        type=int,
        default=None,
        help="Optional key/value attention head count for exact GQA KV cache math.",
    )
    parser.add_argument(
        "--head-dim",
        type=int,
        default=None,
        help="Optional head dimension for exact GQA KV cache math.",
    )
    parser.add_argument(
        "--overhead",
        type=float,
        default=0.8,
        help="CUDA/runtime scratch overhead in GiB (default: 0.8).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Print estimate as JSON.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = estimate_vram(
            params_b=args.params,
            quant=args.quant,
            context_length=args.ctx,
            kv_dtype=args.kv_dtype,
            overhead_gb=args.overhead,
            layers=args.layers,
            kv_heads=args.kv_heads,
            head_dim=args.head_dim,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.as_json:
        print(json.dumps(result, indent=2))
    else:
        print(_format_text(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
