#!/usr/bin/env bash
# ────────────────────────────────────────────────────────────────────
# Net-GPT: Batch Model Evaluation
# Evaluates all fine-tuned model checkpoints in the models/ directory
# and generates a unified comparison report.
#
# Usage: bash scripts/evaluate_all_models.sh
# ────────────────────────────────────────────────────────────────────

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
MODELS_DIR="${PROJECT_DIR}/models"
RESULTS_DIR="${PROJECT_DIR}/results"
TEST_DATA="${PROJECT_DIR}/data/processed/test.json"

echo "╔══════════════════════════════════════════════════════════════╗"
echo "║           Net-GPT — Batch Model Evaluation                   ║"
echo "╚══════════════════════════════════════════════════════════════╝"

if [ ! -f "${TEST_DATA}" ]; then
    echo "❌ Test data not found: ${TEST_DATA}"
    echo "   Run data preprocessing first."
    exit 1
fi

mkdir -p "${RESULTS_DIR}"

# Find all model directories
MODEL_DIRS=$(find "${MODELS_DIR}" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | sort)

if [ -z "${MODEL_DIRS}" ]; then
    echo "❌ No model checkpoints found in ${MODELS_DIR}/"
    echo "   Fine-tune a model first with src/fine_tuning/qlora_trainer.py"
    exit 1
fi

echo ""
echo "Found models:"
for model_dir in ${MODEL_DIRS}; do
    model_name=$(basename "${model_dir}")
    echo "  • ${model_name}"
done
echo ""

# Evaluate each model
for model_dir in ${MODEL_DIRS}; do
    model_name=$(basename "${model_dir}")
    pred_file="${RESULTS_DIR}/pred_${model_name}.json"
    eval_file="${RESULTS_DIR}/eval_${model_name}.json"

    echo "━━━ Evaluating: ${model_name} ━━━"

    # Predict
    echo "  → Generating predictions..."
    python "${PROJECT_DIR}/src/inference/predict.py" \
        --model "${model_dir}" \
        --input "${TEST_DATA}" \
        --output "${pred_file}"

    # Evaluate
    echo "  → Computing accuracy metrics..."
    python "${PROJECT_DIR}/src/inference/evaluate.py" \
        --predictions "${pred_file}" \
        --output "${eval_file}"

    echo "  → Results saved to: ${eval_file}"
    echo ""
done

# Generate comparison table
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║                    Comparison Summary                        ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

python -c "
import json
import glob
import os

results_dir = '${RESULTS_DIR}'
eval_files = sorted(glob.glob(os.path.join(results_dir, 'eval_*.json')))

if not eval_files:
    print('No evaluation files found.')
    exit()

print(f'{\"Model\":<30} {\"Overall\":>10} {\"Zero-Err\":>10} {\"Latency\":>10}')
print('─' * 65)

for ef in eval_files:
    name = os.path.basename(ef).replace('eval_', '').replace('.json', '')
    with open(ef) as f:
        data = json.load(f)
    overall = data.get('summary', {}).get('overall_accuracy', 0)
    zero_err = data.get('error_distribution', {}).get('0 err.', 0)
    latency = data.get('latency_stats', {}).get('mean_seconds', 0)
    print(f'{name:<30} {overall:>9.1f}% {zero_err:>9.1f}% {latency:>9.3f}s')

print('─' * 65)
print(f'Evaluated {len(eval_files)} models.')
"

echo ""
echo "All evaluations complete. Results in: ${RESULTS_DIR}/"
