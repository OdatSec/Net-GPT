"""
Net-GPT: Evaluation Module
Computes per-field accuracy, error distributions, and cost-efficiency
metrics for generated TCP packet predictions.

Reference: Tables 5–12 — Effectiveness analysis
Paper: Net-GPT (IEEE/ACM SEC 2023)
"""

import argparse
import json
import logging
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


FIELD_NAMES = [
    "Src_IP", "Dst_IP", "Src_Port", "Dst_Port",
    "Flag", "Seq", "Ack", "Length",
]


# ────────────────────────────────────────────────────────────────────
# Per-Field Accuracy (Tables 5–6)
# ────────────────────────────────────────────────────────────────────

def compute_per_field_accuracy(
    results: List[Dict],
) -> Dict[str, float]:
    """
    Compute prediction accuracy for each TCP field.

    Replicates the evaluation methodology from Tables 5 and 6
    in the paper, computing the correction rate (in percentage)
    for each of the 8 TCP packet fields.

    Args:
        results: List of prediction results with 'prediction' and
                 'ground_truth' dictionaries.

    Returns:
        Dictionary mapping field names to accuracy percentages.
    """
    field_correct = defaultdict(int)
    field_total = defaultdict(int)

    for result in results:
        pred = result.get("prediction")
        gt = result.get("ground_truth")

        if pred is None or gt is None:
            continue

        for field in FIELD_NAMES:
            if field in gt:
                field_total[field] += 1
                if field in pred and str(pred[field]) == str(gt[field]):
                    field_correct[field] += 1

    accuracy = {}
    for field in FIELD_NAMES:
        total = field_total.get(field, 0)
        correct = field_correct.get(field, 0)
        accuracy[field] = round(correct / total * 100, 3) if total > 0 else 0.0

    return accuracy


def compute_overall_accuracy(
    per_field: Dict[str, float],
) -> float:
    """
    Compute the overall average accuracy across all fields.

    Args:
        per_field: Per-field accuracy dictionary.

    Returns:
        Overall accuracy percentage.
    """
    if not per_field:
        return 0.0
    return round(sum(per_field.values()) / len(per_field), 3)


# ────────────────────────────────────────────────────────────────────
# Error Distribution (Tables 7–8)
# ────────────────────────────────────────────────────────────────────

def compute_error_distribution(
    results: List[Dict],
) -> Dict[str, float]:
    """
    Compute the distribution of per-packet error counts.

    Replicates Tables 7 and 8: for each generated packet, count
    how many fields are incorrect and produce a distribution.

    Args:
        results: List of prediction results.

    Returns:
        Dictionary mapping error counts ('0 err', '1 err', etc.)
        to percentages.
    """
    error_counts = Counter()
    valid_count = 0

    for result in results:
        pred = result.get("prediction")
        gt = result.get("ground_truth")

        if pred is None or gt is None:
            continue

        valid_count += 1
        errors = 0
        for field in FIELD_NAMES:
            if field in gt:
                if field not in pred or str(pred[field]) != str(gt[field]):
                    errors += 1

        error_counts[errors] += 1

    distribution = {}
    for errors in range(9):  # 0–8 fields
        count = error_counts.get(errors, 0)
        pct = round(count / valid_count * 100, 3) if valid_count > 0 else 0.0
        if errors <= 2:
            distribution[f"{errors} err{'s' if errors > 1 else '.'}"] = pct
        elif errors <= 5:
            distribution.setdefault("3-5 errs.", 0.0)
            distribution["3-5 errs."] += pct
        else:
            key = f"{errors} errs."
            distribution[key] = pct

    return distribution


# ────────────────────────────────────────────────────────────────────
# Per-Field Error Rates (Tables 7–8, rightmost columns)
# ────────────────────────────────────────────────────────────────────

def compute_per_field_error_rates(
    results: List[Dict],
) -> Dict[str, float]:
    """
    Compute the error rate contribution of each field — identifies
    which fields are most responsible for prediction errors.

    In the paper, Flags, Seq#, and Ack# are the primary error sources.

    Args:
        results: List of prediction results.

    Returns:
        Dictionary mapping field names to error rate percentages.
    """
    field_errors = defaultdict(int)
    valid_count = 0

    for result in results:
        pred = result.get("prediction")
        gt = result.get("ground_truth")

        if pred is None or gt is None:
            continue

        valid_count += 1
        for field in FIELD_NAMES:
            if field in gt:
                if field not in pred or str(pred[field]) != str(gt[field]):
                    field_errors[field] += 1

    rates = {}
    for field in FIELD_NAMES:
        errors = field_errors.get(field, 0)
        rates[field] = round(errors / valid_count * 100, 3) if valid_count > 0 else 0.0

    return rates


# ────────────────────────────────────────────────────────────────────
# Response Time Benchmarking
# ────────────────────────────────────────────────────────────────────

def compute_latency_stats(
    results: List[Dict],
) -> Dict[str, float]:
    """
    Compute response time statistics from inference results.

    Reference: Section 5.3 — Response time measurements for
    Llama-2-13B (108.311s), GPT-2 (5.18s), Distil-GPT-2 (2.3136s).

    Args:
        results: List of prediction results with 'latency_ms' field.

    Returns:
        Dictionary with mean, median, min, max, and speedup ratios.
    """
    latencies = [r["latency_ms"] for r in results if "latency_ms" in r]

    if not latencies:
        return {"mean_ms": 0, "median_ms": 0, "min_ms": 0, "max_ms": 0}

    latencies.sort()
    n = len(latencies)

    return {
        "mean_ms": round(sum(latencies) / n, 2),
        "median_ms": round(latencies[n // 2], 2),
        "min_ms": round(latencies[0], 2),
        "max_ms": round(latencies[-1], 2),
        "mean_seconds": round(sum(latencies) / n / 1000, 3),
        "total_predictions": n,
    }


# ────────────────────────────────────────────────────────────────────
# Capability Ratio (Tables 9–12)
# ────────────────────────────────────────────────────────────────────

def compute_capability_ratio(
    model_accuracy: float,
    reference_accuracy: float,
) -> float:
    """
    Compute the 'capability' metric used in Tables 9–12.
    Measures what percentage of the reference model's accuracy
    the evaluated model achieves.

    Example from paper: Distil-GPT-2 achieves 77.897% of Llama-2-7B.

    Args:
        model_accuracy: Overall accuracy of the evaluated model.
        reference_accuracy: Overall accuracy of the reference model.

    Returns:
        Capability percentage.
    """
    if reference_accuracy == 0:
        return 0.0
    return round(model_accuracy / reference_accuracy * 100, 3)


# ────────────────────────────────────────────────────────────────────
# Full Evaluation Report
# ────────────────────────────────────────────────────────────────────

def generate_evaluation_report(results: List[Dict]) -> Dict:
    """
    Generate a comprehensive evaluation report matching the paper's
    analysis format.

    Args:
        results: List of prediction results.

    Returns:
        Complete evaluation report dictionary.
    """
    per_field = compute_per_field_accuracy(results)
    overall = compute_overall_accuracy(per_field)
    error_dist = compute_error_distribution(results)
    field_errors = compute_per_field_error_rates(results)
    latency = compute_latency_stats(results)

    valid_predictions = sum(
        1 for r in results if r.get("prediction") is not None
    )

    report = {
        "summary": {
            "total_samples": len(results),
            "valid_predictions": valid_predictions,
            "parse_success_rate": round(
                valid_predictions / len(results) * 100, 2,
            ) if results else 0,
            "overall_accuracy": overall,
        },
        "per_field_accuracy": per_field,
        "error_distribution": error_dist,
        "per_field_error_rates": field_errors,
        "latency_stats": latency,
    }

    return report


# ────────────────────────────────────────────────────────────────────
# CLI
# ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Net-GPT Evaluator — Per-field accuracy and error analysis",
    )
    parser.add_argument(
        "--predictions", "-p", required=True,
        help="Path to predictions JSON from predict.py",
    )
    parser.add_argument(
        "--output", "-o", required=True,
        help="Path to output evaluation report JSON",
    )
    args = parser.parse_args()

    with open(args.predictions) as f:
        results = json.load(f)

    logger.info("Evaluating %d predictions", len(results))
    report = generate_evaluation_report(results)

    # Print summary
    print("\n" + "=" * 60)
    print("NET-GPT EVALUATION REPORT")
    print("=" * 60)
    print(f"\n  Total samples:       {report['summary']['total_samples']}")
    print(f"  Valid predictions:   {report['summary']['valid_predictions']}")
    print(f"  Overall accuracy:    {report['summary']['overall_accuracy']}%")
    print(f"\n  Per-field accuracy:")
    for field, acc in report["per_field_accuracy"].items():
        bar = "█" * int(acc / 2) + "░" * (50 - int(acc / 2))
        print(f"    {field:>10s}: {bar} {acc:.1f}%")
    print(f"\n  Error distribution:")
    for err, pct in report["error_distribution"].items():
        print(f"    {err:>12s}: {pct:.1f}%")
    if report["latency_stats"]["mean_ms"] > 0:
        print(f"\n  Avg. latency:        {report['latency_stats']['mean_seconds']}s")
    print("=" * 60 + "\n")

    # Save
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w") as f:
        json.dump(report, f, indent=2)

    logger.info("Report saved to %s", args.output)


if __name__ == "__main__":
    main()
