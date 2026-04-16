# Changelog

All notable changes to the Net-GPT project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0] — 2023-12-06

### 🎉 Initial Release — IEEE/ACM SEC 2023

Published at the *2023 IEEE/ACM Symposium on Edge Computing (SEC)*, Wilmington, DE.

**DOI:** [10.1145/3583740.3626809](https://doi.org/10.1145/3583740.3626809)

### Added

#### Core System
- Complete Net-GPT MITM attack pipeline implementation
- QLoRA fine-tuning pipeline with NF4 quantization
- PCAP extraction and TCP session processing (`src/data_preprocessing/`)
- Packet prediction inference engine (`src/inference/predict.py`)
- Per-field accuracy evaluation module (`src/inference/evaluate.py`)
- Response time benchmarking (`src/inference/benchmark.py`)

#### Attack Modules
- ARP cache poisoning (`src/attacks/arp_poisoning.py`)
- TCP session hijacking — semi and full modes (`src/attacks/session_hijack.py`)
- WiFi de-authentication (`src/attacks/deauth_attack.py`)
- MITM orchestration controller (`src/attacks/mitm_controller.py`)
- Scapy packet crafting and injection (`src/packet_crafting/`)

#### Model Configurations
- Llama-2-13B QLoRA config (13B params — highest accuracy)
- Llama-2-7B QLoRA config (7B params — balanced)
- GPT-2 QLoRA config (137M params — compact)
- Distil-GPT-2 QLoRA config (82M params — edge deployment)

#### Documentation
- Comprehensive README with results tables, architecture diagrams, and usage
- Detailed methodology walkthrough (`docs/METHODOLOGY.md`)
- Complete results tables reproducing Tables 5–12 (`docs/RESULTS.md`)
- Edge computing deployment guide (`docs/EDGE_DEPLOYMENT.md`)
- Security policy and responsible use guidelines (`SECURITY.md`)
- Contribution guidelines (`CONTRIBUTING.md`)

#### Reproducibility
- Full experiment reproduction script (`scripts/run_all_experiments.sh`)
- Dataset download helper (`scripts/download_dataset.sh`)
- GitHub Actions CI workflow
- Machine-readable citation (`CITATION.cff`)

### Research Findings
- **95.3%** overall packet prediction accuracy (Llama-2-13B)
- **94.1%** overall accuracy (Llama-2-7B)
- **47×** speedup with Distil-GPT-2 at 77.9% capability retention
- **76.2%** zero-error packet generation rate
- Larger datasets with fewer epochs optimal for accuracy
