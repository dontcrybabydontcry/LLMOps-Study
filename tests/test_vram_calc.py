"""Tests for tools/vram_calc.py."""

from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stdout

from tools import vram_calc


class TestVramCalc(unittest.TestCase):
    def test_8b_q4_fits_8gb_or_12gb(self) -> None:
        result = vram_calc.estimate_vram(params_b=8.0, quant="q4_k_m", context_length=4096)
        self.assertEqual(result["kv_mode"], "heuristic")
        self.assertGreater(result["weights_gb"], 4.0)
        self.assertLess(result["weights_gb"], 5.0)
        self.assertIn(8, result["fits_gpus"])
        self.assertIn(24, result["fits_gpus"])

    def test_70b_q4_needs_48gb_plus(self) -> None:
        result = vram_calc.estimate_vram(params_b=70.0, quant="q4_k_m", context_length=8192)
        self.assertNotIn(24, result["fits_gpus"])
        self.assertIn(80, result["fits_gpus"])

    def test_exact_gqa_kv_cache_mode(self) -> None:
        # 2 * 32 layers * 8 kv_heads * 128 dim * 4096 tokens * 2 bytes = 536870912 bytes = 0.5 GiB
        result = vram_calc.estimate_vram(
            params_b=8.0,
            quant="fp16",
            context_length=4096,
            kv_dtype="fp16",
            layers=32,
            kv_heads=8,
            head_dim=128,
        )
        self.assertEqual(result["kv_mode"], "exact_gqa")
        self.assertAlmostEqual(float(result["kv_cache_gb"]), 0.5, places=2)

    def test_invalid_inputs_raise(self) -> None:
        with self.assertRaises(ValueError):
            vram_calc.estimate_vram(params_b=8.0, quant="unknown_quant")
        with self.assertRaises(ValueError):
            vram_calc.estimate_vram(params_b=0, quant="q4_k_m")
        with self.assertRaises(ValueError):
            vram_calc.estimate_vram(params_b=8.0, quant="q4_k_m", layers=32)

    def test_cli_json_output(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = vram_calc.main(["--params", "8", "--quant", "q4_k_m", "--ctx", "8192", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["quant"], "q4_k_m")
        self.assertEqual(payload["context_length"], 8192)


if __name__ == "__main__":
    unittest.main()
