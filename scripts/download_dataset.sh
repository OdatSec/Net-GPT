#!/usr/bin/env bash
# ────────────────────────────────────────────────────────────────────
# Net-GPT: Dataset Download Helper
# Downloads the public Tcpreplay network traffic dataset used in the paper.
# Source: https://tcpreplay.appneta.com/wiki/captures.html
# ────────────────────────────────────────────────────────────────────

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_DIR="$(dirname "$SCRIPT_DIR")/data/raw"

echo "╔══════════════════════════════════════════════════════════════╗"
echo "║          Net-GPT — Dataset Download Helper                   ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""
echo "This script helps you obtain the network traffic datasets"
echo "used in the Net-GPT experiments."
echo ""
echo "Dataset source: Tcpreplay Network Traffic Repository"
echo "Reference: [9] in the paper"
echo "URL: https://tcpreplay.appneta.com/wiki/captures.html"
echo ""

mkdir -p "${DATA_DIR}"

echo "Required files:"
echo "  1. bigFlows.pcap  — Fine-tuning data (368 MB, 791K packets)"
echo "  2. smallFlows.pcap — Testing data (9.4 MB, 14K packets)"
echo ""
echo "Download from: https://tcpreplay.appneta.com/wiki/captures.html"
echo "Place files in: ${DATA_DIR}/"
echo ""

# Check if files exist
if [ -f "${DATA_DIR}/bigFlows.pcap" ]; then
    echo "✅ bigFlows.pcap found"
    ls -lh "${DATA_DIR}/bigFlows.pcap"
else
    echo "❌ bigFlows.pcap not found"
fi

if [ -f "${DATA_DIR}/smallFlows.pcap" ]; then
    echo "✅ smallFlows.pcap found"
    ls -lh "${DATA_DIR}/smallFlows.pcap"
else
    echo "❌ smallFlows.pcap not found"
fi

echo ""
echo "After downloading, process with:"
echo "  python src/data_preprocessing/pcap_extractor.py \\"
echo "      --input data/raw/bigFlows.pcap \\"
echo "      --output data/processed/train.json \\"
echo "      --max-packets 100000"
echo ""
echo "  python src/data_preprocessing/pcap_extractor.py \\"
echo "      --input data/raw/smallFlows.pcap \\"
echo "      --output data/processed/test.json"
