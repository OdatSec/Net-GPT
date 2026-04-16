"""
Net-GPT: Response Time Benchmarking
Measures inference latency across all model configurations to reproduce
the response time comparisons from Section 5.3.

Reference: Section 5.3 — Using Smaller LLMs for Prediction
Paper: Net-GPT (IEEE/ACM SEC 2023)

Key results:
  - Llama-2-13B: 108.311s per prediction
  - GPT-2:       5.18s   (21× faster)
  - Distil-GPT-2: 2.3136s (47× faster)
"""

import argparse
import json
import logging
import time
from pathlib import Path
from typing import Dict, List

import torch

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def benchmark_model(
    model_path: str,
    test_data_path: str,
    num_samples: int = 100,
    warmup: int = 5,
) -> Dict:
    """
    Benchmark inference latency for a Net-GPT model.

    Args:
        model_path: Path to the fine-tuned model.
        test_data_path: Path to test data JSON.
        num_samples: Number of predictions to benchmark.
        warmup: Number of warmup predictions (excluded from timing).

    Returns:
        Dictionary with timing statistics.
    """
    from src.inference.predict import load_model, predict_next_packet

    model, tokenizer = load_model(model_path)

    with open(test_data_path) as f:
        test_data = json.load(f)[:num_samples + warmup]

    # Warmup
    logger.info("Warming up (%d predictions)...", warmup)
    for entry in test_data[:warmup]:
        predict_next_packet(model, tokenizer, entry["#Previous_Packet"])

    # Benchmark
    latencies = []
    logger.info("Benchmarking %d predictions...", num_samples)

    for entry in test_data[warmup:warmup + num_samples]:
        start = time.perf_counter()
        predict_next_packet(model, tokenizer, entry["#Previous_Packet"])
        elapsed = time.perf_counter() - start
        latencies.append(elapsed)

    latencies.sort()
    n = len(latencies)

    results = {
        "model_path": model_path,
        "num_samples": n,
        "mean_seconds": round(sum(latencies) / n, 4),
        "median_seconds": round(latencies[n // 2], 4),
        "p95_seconds": round(latencies[int(n * 0.95)], 4),
        "p99_seconds": round(latencies[int(n * 0.99)], 4),
        "min_seconds": round(latencies[0], 4),
        "max_seconds": round(latencies[-1], 4),
        "total_seconds": round(sum(latencies), 4),
        "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU",
    }

    # Print results
    print("\n" + "=" * 50)
    print(f"BENCHMARK: {model_path}")
    print("=" * 50)
    print(f"  Mean:   {results['mean_seconds']:.4f}s")
    print(f"  Median: {results['median_seconds']:.4f}s")
    print(f"  P95:    {results['p95_seconds']:.4f}s")
    print(f"  P99:    {results['p99_seconds']:.4f}s")
    print(f"  GPU:    {results['gpu_name']}")
    print("=" * 50)

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Net-GPT Benchmark — Response time measurement",
    )
    parser.add_argument("--model", required=True, help="Model path")
    parser.add_argument("--test-data", required=True, help="Test data JSON")
    parser.add_argument("--num-samples", type=int, default=100, help="Samples")
    parser.add_argument("--output", default=None, help="Output JSON")

    args = parser.parse_args()

    results = benchmark_model(args.model, args.test_data, args.num_samples)

    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        with open(args.output, "w") as f:
            json.dump(results, f, indent=2)
        logger.info("Results saved to %s", args.output)


if __name__ == "__main__":
    main()
