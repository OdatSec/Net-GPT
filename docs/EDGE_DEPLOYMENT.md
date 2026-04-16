# Net-GPT — Edge Deployment Guide

## Overview

One of Net-GPT's key findings is that **smaller LLMs can be deployed on edge computing platforms** for real-time packet prediction. This guide documents the deployment considerations from Section 5.3 of the paper.

---

## Edge Computing Architecture

```
┌────────────────────────┐     Wireless     ┌────────────────────────┐
│   Malicious UAV        │◄───────────────►│   Edge Server          │
│                        │   (low-latency)  │                        │
│  • Packet interception │                  │  • GPU (RTX 4090)      │
│  • Scapy injection     │                  │  • Fine-tuned LLM      │
│  • Attack positioning  │                  │  • QLoRA inference      │
└────────────────────────┘                  └────────────────────────┘
```

## Model Selection for Edge Deployment

| Model | Parameters | VRAM Required | Response Time | Recommended Platform |
|---|:---:|:---:|:---:|---|
| Llama-2-13B | 13B | ~16 GB (4-bit) | 108.3s | Server GPU |
| Llama-2-7B | 7B | ~8 GB (4-bit) | ~50s | Desktop GPU |
| GPT-2 | 137M | ~1 GB | 5.18s | Laptop GPU |
| **Distil-GPT-2** | **82M** | **~0.5 GB** | **2.31s** | **Edge device / Jetson** |

## Key Findings for Edge Deployment

### 1. Model Size vs. Speed Tradeoff
- **47× speedup** from Llama-2-13B to Distil-GPT-2
- Only **~22% accuracy degradation** for the speed improvement
- For time-sensitive operations, smaller models are strongly preferred

### 2. Dataset Size Matters More Than Epochs
- 100K packets with 2 epochs > 20K packets with 10 epochs
- More training data improves **Flags field** prediction — critical for session stability
- Recommendation: Maximize dataset diversity over training duration

### 3. Task Partitioning for Hybrid Deployment
The paper suggests a **hybrid architecture** where:
- **Edge device (UAV-mounted)**: Runs Distil-GPT-2 for fast, low-accuracy predictions
- **Edge server (ground-based)**: Runs Llama-2-13B for high-accuracy critical predictions
- **Task routing**: Simple fields → local model; complex fields → server model

## Hardware Recommendations

### Minimum Edge Device
- NVIDIA Jetson Xavier NX or similar
- 8 GB RAM minimum
- Model: Distil-GPT-2 (82M parameters)
- Expected response: ~2–5 seconds

### Recommended Edge Server
- NVIDIA RTX 4090 (as used in paper)
- 24 GB VRAM
- Model: Llama-2-13B with QLoRA
- Expected response: ~100–110 seconds

### Optimization Techniques
1. **Quantization**: NF4 via bitsandbytes (already implemented)
2. **Batching**: Group multiple prediction queries
3. **Caching**: Cache predictions for repeated session patterns
4. **ONNX export**: Convert fine-tuned models for inference optimization
