#!/usr/bin/env bash
# ────────────────────────────────────────────────────────────────────
# Net-GPT: Reproduce All Paper Results
# IEEE/ACM SEC 2023 — Tables 5–12, Figure 4
#
# Usage: bash scripts/run_all_experiments.sh
# Prerequisites: GPU with ≥24GB VRAM, processed data in data/processed/
# ────────────────────────────────────────────────────────────────────

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
RESULTS_DIR="${PROJECT_DIR}/results"

echo "╔══════════════════════════════════════════════════════════════╗"
echo "║            Net-GPT — Full Experiment Reproduction           ║"
echo "║         IEEE/ACM Symposium on Edge Computing 2023           ║"
echo "╚══════════════════════════════════════════════════════════════╝"

mkdir -p "${RESULTS_DIR}"

# ─── Experiment 1: Llama-2-13B across dataset sizes (Table 5) ────
echo ""
echo "━━━ Experiment 1: Llama-2-13B, 1 Epoch (Table 5) ━━━"
for size in 20000 40000 60000 80000 100000; do
    echo "  → Training with ${size} packets..."
    python "${PROJECT_DIR}/src/fine_tuning/qlora_trainer.py" \
        --model meta-llama/Llama-2-13b-hf \
        --dataset "${PROJECT_DIR}/data/processed/train.json" \
        --output "${PROJECT_DIR}/models/llama2-13b-${size}" \
        --epochs 1 \
        --max-samples "${size}"

    echo "  → Evaluating..."
    python "${PROJECT_DIR}/src/inference/predict.py" \
        --model "${PROJECT_DIR}/models/llama2-13b-${size}" \
        --input "${PROJECT_DIR}/data/processed/test.json" \
        --output "${RESULTS_DIR}/pred_llama2_13b_${size}.json"

    python "${PROJECT_DIR}/src/inference/evaluate.py" \
        --predictions "${RESULTS_DIR}/pred_llama2_13b_${size}.json" \
        --output "${RESULTS_DIR}/eval_llama2_13b_${size}.json"
done

# ─── Experiment 2: Llama-2-7B across dataset sizes (Table 6) ─────
echo ""
echo "━━━ Experiment 2: Llama-2-7B, 1 Epoch (Table 6) ━━━"
for size in 20000 40000 60000 80000 100000; do
    echo "  → Training with ${size} packets..."
    python "${PROJECT_DIR}/src/fine_tuning/qlora_trainer.py" \
        --model meta-llama/Llama-2-7b-hf \
        --dataset "${PROJECT_DIR}/data/processed/train.json" \
        --output "${PROJECT_DIR}/models/llama2-7b-${size}" \
        --epochs 1 \
        --max-samples "${size}"

    python "${PROJECT_DIR}/src/inference/predict.py" \
        --model "${PROJECT_DIR}/models/llama2-7b-${size}" \
        --input "${PROJECT_DIR}/data/processed/test.json" \
        --output "${RESULTS_DIR}/pred_llama2_7b_${size}.json"

    python "${PROJECT_DIR}/src/inference/evaluate.py" \
        --predictions "${RESULTS_DIR}/pred_llama2_7b_${size}.json" \
        --output "${RESULTS_DIR}/eval_llama2_7b_${size}.json"
done

# ─── Experiment 3: Cost-efficiency — varying epochs (Figure 4) ───
echo ""
echo "━━━ Experiment 3: Cost-Efficiency Sweep (Figure 4) ━━━"
for model_name in "meta-llama/Llama-2-13b-hf" "meta-llama/Llama-2-7b-hf"; do
    short_name=$(echo "$model_name" | sed 's/.*\///' | tr '[:upper:]' '[:lower:]')
    for combo in "100000:2" "60000:3" "20000:10"; do
        IFS=':' read -r size epochs <<< "$combo"
        echo "  → ${short_name}: ${size} packets, ${epochs} epochs"
        python "${PROJECT_DIR}/src/fine_tuning/qlora_trainer.py" \
            --model "$model_name" \
            --dataset "${PROJECT_DIR}/data/processed/train.json" \
            --output "${PROJECT_DIR}/models/${short_name}-${size}-${epochs}ep" \
            --epochs "${epochs}" \
            --max-samples "${size}"

        python "${PROJECT_DIR}/src/inference/predict.py" \
            --model "${PROJECT_DIR}/models/${short_name}-${size}-${epochs}ep" \
            --input "${PROJECT_DIR}/data/processed/test.json" \
            --output "${RESULTS_DIR}/pred_${short_name}_${size}_${epochs}ep.json"

        python "${PROJECT_DIR}/src/inference/evaluate.py" \
            --predictions "${RESULTS_DIR}/pred_${short_name}_${size}_${epochs}ep.json" \
            --output "${RESULTS_DIR}/eval_${short_name}_${size}_${epochs}ep.json"
    done
done

# ─── Experiment 4: Smaller LLMs — GPT-2 (Tables 9–10) ───────────
echo ""
echo "━━━ Experiment 4: GPT-2 (Tables 9-10) ━━━"
python "${PROJECT_DIR}/src/fine_tuning/qlora_trainer.py" \
    --model gpt2 \
    --dataset "${PROJECT_DIR}/data/processed/train.json" \
    --output "${PROJECT_DIR}/models/gpt2-100k" \
    --epochs 1

python "${PROJECT_DIR}/src/inference/predict.py" \
    --model "${PROJECT_DIR}/models/gpt2-100k" \
    --input "${PROJECT_DIR}/data/processed/test.json" \
    --output "${RESULTS_DIR}/pred_gpt2_100k.json"

python "${PROJECT_DIR}/src/inference/evaluate.py" \
    --predictions "${RESULTS_DIR}/pred_gpt2_100k.json" \
    --output "${RESULTS_DIR}/eval_gpt2_100k.json"

# ─── Experiment 5: Distil-GPT-2 epoch ablation (Tables 11–12) ───
echo ""
echo "━━━ Experiment 5: Distil-GPT-2 Epoch Ablation (Tables 11-12) ━━━"
for epochs in 1 5 10; do
    for size in 20000 50000 100000; do
        echo "  → distilgpt2: ${size} packets, ${epochs} epochs"
        python "${PROJECT_DIR}/src/fine_tuning/qlora_trainer.py" \
            --model distilgpt2 \
            --dataset "${PROJECT_DIR}/data/processed/train.json" \
            --output "${PROJECT_DIR}/models/distilgpt2-${size}-${epochs}ep" \
            --epochs "${epochs}" \
            --max-samples "${size}"

        python "${PROJECT_DIR}/src/inference/predict.py" \
            --model "${PROJECT_DIR}/models/distilgpt2-${size}-${epochs}ep" \
            --input "${PROJECT_DIR}/data/processed/test.json" \
            --output "${RESULTS_DIR}/pred_distilgpt2_${size}_${epochs}ep.json"

        python "${PROJECT_DIR}/src/inference/evaluate.py" \
            --predictions "${RESULTS_DIR}/pred_distilgpt2_${size}_${epochs}ep.json" \
            --output "${RESULTS_DIR}/eval_distilgpt2_${size}_${epochs}ep.json"
    done
done

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║                All experiments completed!                    ║"
echo "║         Results saved to: results/                           ║"
echo "╚══════════════════════════════════════════════════════════════╝"
