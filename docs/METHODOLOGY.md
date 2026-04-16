# Net-GPT — Detailed Methodology

## Research Context

This document provides a detailed walkthrough of the Net-GPT methodology as presented in:

> **Net-GPT: A LLM-Empowered Man-in-the-Middle Chatbot for Unmanned Aerial Vehicle**
> Brett Piggott, Siddhant Patil, Guohuan Feng, Ibrahim Odat, Rajdeep Mukherjee, Balakrishnan Dharmalingam, Anyi Liu
> *IEEE/ACM Symposium on Edge Computing (SEC 2023)*

---

## 1. Problem Statement

The convergence of Large Language Models with cyber-physical systems creates a new attack surface: **LLMs can be fine-tuned to understand network protocols** and generate realistic packets, enabling sophisticated Man-in-the-Middle attacks against UAV communication systems.

Net-GPT demonstrates this capability through three research questions:

| RQ | Question | Key Finding |
|---|---|---|
| **RQ1** | Does larger model size significantly improve effectiveness? | Marginal improvement (95.3% vs 94.1% for 13B vs 7B) |
| **RQ2** | What balances dataset quantity vs. training epochs? | Larger datasets with fewer epochs are optimal |
| **RQ3** | Can smaller LLMs produce comparable results? | Distil-GPT-2 achieves 78% capability at 47× speed |

---

## 2. Threat Model

### Adversary Capabilities
- Malicious UAV on the same network as target UAV and GCS
- Access to a nearby edge server with GPU (e.g., RTX 4090)
- Ability to collect network traffic for model fine-tuning
- Standard network attack tools (ARP spoofing, de-authentication)

### Adversary Goals
1. **Hijack** the benign UAV communication session
2. **Impersonate** both UAV and GCS by generating mimicked TCP packets
3. **Maintain persistence** via protocol-aware packet generation

### Assumptions
- Benign UAV and GCS communicate via TCP
- The edge server is **not compromised** — it processes generic queries
- Standard perimeter defenses may not detect the benign-looking LLM queries

---

## 3. System Architecture (Figure 1)

### Phase 1: UAV Hijacking

Six attack methods target the PX4 autopilot communication layer:

1. **MAC Spoofing** — Layer 2 identity impersonation
2. **Session Hijacking** — TCP session takeover (semi and full variants)
3. **ARP Poisoning** — Bidirectional ARP cache corruption
4. **Packet Injection** — Crafted packet insertion after positioning
5. **Flooding Attack** — Resource exhaustion (DoS)
6. **De-authentication** — WiFi disassociation forcing reconnection

### Phase 2: LLM-Powered Packet Generation

After establishing MITM position, the attack pipeline operates as:

```
Intercepted Packet → Edge Server Query → LLM Inference → Scapy Craft → Network Inject
```

---

## 4. Fine-Tuning Pipeline (Section 4.2)

### Data Preparation
- Source: Tcpreplay public traffic repository (bigFlows.pcap)
- Tool: tshark for TCP session extraction
- Pre-processing: 350 lines of Python code
- Output: JSON format with `#Previous_Packet`, `#Predicted_Packet`, `#Context` sections

### QLoRA Configuration (Table 2)
- NF4 quantization for memory-efficient training
- LoRA rank 64 with alpha 16
- Paged AdamW 32-bit optimizer
- Constant learning rate schedule at 2e-4

### Model Selection (Table 4)
Models chosen to span the parameter-count spectrum:
- **Llama-2-13B**: Maximum accuracy reference
- **Llama-2-7B**: Balanced accuracy/cost
- **GPT-2 (137M)**: Compact alternative
- **Distil-GPT-2 (82M)**: Ultra-lightweight for edge deployment

---

## 5. Evaluation Framework (Section 5)

### Per-Field Accuracy
Each predicted TCP packet is evaluated across 8 fields independently:
`Src_IP`, `Dst_IP`, `Src_Port`, `Dst_Port`, `Flag`, `Seq#`, `Ack#`, `Length`

### Error Distribution Analysis
Packets categorized by number of incorrect fields (0–8 errors).
Key finding: 76.2% zero-error, 20.3% single-error (easily correctable).

### Cost-Efficiency Testing
Three dataset/epoch combinations evaluated:
- 100K packets / 2 epochs (best)
- 60K packets / 3 epochs
- 20K packets / 10 epochs

### Response Time Benchmarking
- Llama-2-13B: 108.311 seconds
- GPT-2: 5.18 seconds (21× faster)
- Distil-GPT-2: 2.3136 seconds (47× faster)

---

## 6. Reproducibility

All experiments can be reproduced using the provided scripts:

```bash
# Full reproduction
bash scripts/run_all_experiments.sh

# Individual model evaluation
python src/fine_tuning/qlora_trainer.py --model meta-llama/Llama-2-13b-hf --dataset data/processed/train.json --output models/llama2-13b --epochs 1
python src/inference/predict.py --model models/llama2-13b --input data/processed/test.json --output results/predictions.json
python src/inference/evaluate.py --predictions results/predictions.json --output results/evaluation.json
```
