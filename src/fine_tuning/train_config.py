"""
Net-GPT: Training Configuration Module
Defines hyperparameter configurations for all models evaluated in the paper.

Reference: Table 2 — QLoRA parameters
Paper: Net-GPT (IEEE/ACM SEC 2023)
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class TrainConfig:
    """Base training configuration following Table 2."""

    # Model
    model_name: str = "meta-llama/Llama-2-13b-hf"
    model_short_name: str = "llama2-13b"

    # QLoRA
    quant_type: str = "nf4"
    lora_r: int = 64
    lora_alpha: int = 16
    lora_dropout: float = 0.1
    target_modules: List[str] = field(
        default_factory=lambda: ["q_proj", "v_proj", "k_proj", "o_proj"],
    )

    # Training
    batch_size: int = 8
    gradient_accumulation_steps: int = 12
    learning_rate: float = 2e-4
    max_grad_norm: float = 0.3
    warmup_ratio: float = 0.03
    lr_scheduler_type: str = "constant"
    logging_steps: int = 10
    optimizer: str = "paged_adamw_32bit"
    num_epochs: int = 1
    max_seq_length: int = 512

    # Data
    max_samples: Optional[int] = None


# Pre-defined configs for all paper experiments
CONFIGS: Dict[str, TrainConfig] = {
    "llama2-13b": TrainConfig(
        model_name="meta-llama/Llama-2-13b-hf",
        model_short_name="llama2-13b",
    ),
    "llama2-7b": TrainConfig(
        model_name="meta-llama/Llama-2-7b-hf",
        model_short_name="llama2-7b",
    ),
    "gpt2": TrainConfig(
        model_name="gpt2",
        model_short_name="gpt2",
        lora_r=32,
        target_modules=["c_attn", "c_proj"],
        batch_size=16,
        gradient_accumulation_steps=8,
    ),
    "distilgpt2": TrainConfig(
        model_name="distilgpt2",
        model_short_name="distilgpt2",
        lora_r=32,
        target_modules=["c_attn", "c_proj"],
        batch_size=32,
        gradient_accumulation_steps=4,
    ),
}


def get_config(model_key: str) -> TrainConfig:
    """
    Get a pre-defined configuration by model key.

    Args:
        model_key: One of 'llama2-13b', 'llama2-7b', 'gpt2', 'distilgpt2'.

    Returns:
        TrainConfig instance.

    Raises:
        KeyError: If the model key is not recognized.
    """
    if model_key not in CONFIGS:
        raise KeyError(
            f"Unknown model: {model_key}. Available: {list(CONFIGS.keys())}"
        )
    return CONFIGS[model_key]
