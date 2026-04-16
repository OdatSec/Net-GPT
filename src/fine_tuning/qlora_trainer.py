"""
Net-GPT: QLoRA Trainer
Fine-tunes LLMs on TCP session data using Quantized Low-Rank Adaptation
(QLoRA) with NF4 quantization for efficient training on a single GPU.

Reference: Table 2 — QLoRA parameters; Section 4.2 — Fine-tuning
Paper: Net-GPT (IEEE/ACM SEC 2023)
"""

import argparse
import json
import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import torch
from datasets import Dataset
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TrainingArguments,
)
from trl import SFTTrainer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ────────────────────────────────────────────────────────────────────
# QLoRA Configuration (Table 2 in paper)
# ────────────────────────────────────────────────────────────────────

@dataclass
class QLoRAConfig:
    """
    QLoRA hyperparameters as specified in Table 2 of the paper.
    """
    # Quantization
    quant_type: str = "nf4"
    compute_dtype: torch.dtype = torch.float16
    use_double_quant: bool = True

    # LoRA
    lora_r: int = 64
    lora_alpha: int = 16
    lora_dropout: float = 0.1
    target_modules: List[str] = field(
        default_factory=lambda: ["q_proj", "v_proj", "k_proj", "o_proj"],
    )

    # Training — from Table 2
    batch_size: int = 8
    gradient_accumulation_steps: int = 12
    learning_rate: float = 2e-4
    max_grad_norm: float = 0.3
    warmup_ratio: float = 0.03
    lr_scheduler_type: str = "constant"
    logging_steps: int = 10
    optim: str = "paged_adamw_32bit"

    # Epochs — variable per experiment (1–10)
    num_epochs: int = 1
    max_seq_length: int = 512


# ────────────────────────────────────────────────────────────────────
# Data Loading
# ────────────────────────────────────────────────────────────────────

def load_training_data(filepath: str, max_samples: Optional[int] = None) -> Dataset:
    """
    Load fine-tuning data from JSON and convert to HuggingFace Dataset.

    Args:
        filepath: Path to the processed JSON training file.
        max_samples: Limit the number of training samples (for ablation).

    Returns:
        HuggingFace Dataset with 'text' field.
    """
    with open(filepath) as f:
        data = json.load(f)

    if max_samples:
        data = data[:max_samples]

    # Format each entry as a prompt-completion string
    texts = []
    for entry in data:
        text = _format_entry(entry)
        texts.append({"text": text})

    dataset = Dataset.from_list(texts)
    logger.info("Loaded %d training samples from %s", len(dataset), filepath)
    return dataset


def _format_entry(entry: Dict) -> str:
    """Format a training entry as a prompt-completion string."""
    prev = entry["#Previous_Packet"]
    pred = entry["#Predicted_Packet"]
    ctx = entry.get("#Context", "")

    lines = ["#Previous_Packet"]
    for k, v in prev.items():
        lines.append(f"  <{k}:{v}>")
    lines.append(f"#Context\n  {ctx}")
    lines.append("###")
    lines.append("#Predicted_Packet")
    for k, v in pred.items():
        lines.append(f"  <{k}:{v}>")

    return "\n".join(lines)


# ────────────────────────────────────────────────────────────────────
# Model Setup
# ────────────────────────────────────────────────────────────────────

def setup_model_and_tokenizer(
    model_name: str,
    config: QLoRAConfig,
):
    """
    Load the base model with NF4 quantization and apply LoRA adapters.

    Args:
        model_name: HuggingFace model identifier.
        config: QLoRA configuration.

    Returns:
        Tuple of (model, tokenizer).
    """
    logger.info("Loading model: %s with NF4 quantization", model_name)

    # BitsAndBytes quantization config
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type=config.quant_type,
        bnb_4bit_compute_dtype=config.compute_dtype,
        bnb_4bit_use_double_quant=config.use_double_quant,
    )

    # Load base model
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        quantization_config=bnb_config,
        device_map="auto",
        trust_remote_code=True,
    )

    # Prepare for k-bit training
    model = prepare_model_for_kbit_training(model)

    # LoRA config
    lora_config = LoraConfig(
        r=config.lora_r,
        lora_alpha=config.lora_alpha,
        lora_dropout=config.lora_dropout,
        target_modules=config.target_modules,
        bias="none",
        task_type="CAUSAL_LM",
    )

    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()

    # Tokenizer
    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    return model, tokenizer


# ────────────────────────────────────────────────────────────────────
# Training
# ────────────────────────────────────────────────────────────────────

def train(
    model,
    tokenizer,
    dataset: Dataset,
    config: QLoRAConfig,
    output_dir: str,
):
    """
    Execute QLoRA fine-tuning using SFTTrainer.

    Args:
        model: Prepared PEFT model.
        tokenizer: Model tokenizer.
        dataset: Training dataset.
        config: QLoRA configuration.
        output_dir: Directory for checkpoints and final model.
    """
    training_args = TrainingArguments(
        output_dir=output_dir,
        per_device_train_batch_size=config.batch_size,
        gradient_accumulation_steps=config.gradient_accumulation_steps,
        learning_rate=config.learning_rate,
        max_grad_norm=config.max_grad_norm,
        warmup_ratio=config.warmup_ratio,
        lr_scheduler_type=config.lr_scheduler_type,
        logging_steps=config.logging_steps,
        num_train_epochs=config.num_epochs,
        optim=config.optim,
        save_strategy="epoch",
        fp16=True,
        report_to="none",
    )

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=dataset,
        args=training_args,
        max_seq_length=config.max_seq_length,
        dataset_text_field="text",
    )

    logger.info("Starting fine-tuning: %d epochs, batch=%d, lr=%s",
                config.num_epochs, config.batch_size, config.learning_rate)

    trainer.train()

    # Save final model
    trainer.save_model(output_dir)
    tokenizer.save_pretrained(output_dir)

    logger.info("Model saved to %s", output_dir)


# ────────────────────────────────────────────────────────────────────
# CLI
# ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Net-GPT QLoRA Trainer — Fine-tune LLMs for packet prediction",
    )
    parser.add_argument(
        "--model", "-m", required=True,
        help="HuggingFace model name (e.g., meta-llama/Llama-2-13b-hf)",
    )
    parser.add_argument(
        "--dataset", "-d", required=True,
        help="Path to processed training JSON",
    )
    parser.add_argument(
        "--output", "-o", required=True,
        help="Output directory for fine-tuned model",
    )
    parser.add_argument(
        "--epochs", type=int, default=1,
        help="Number of training epochs (default: 1)",
    )
    parser.add_argument(
        "--max-samples", type=int, default=None,
        help="Limit training samples (for ablation studies)",
    )
    parser.add_argument(
        "--batch-size", type=int, default=8,
        help="Per-device batch size (default: 8)",
    )
    parser.add_argument(
        "--learning-rate", type=float, default=2e-4,
        help="Learning rate (default: 2e-4)",
    )

    args = parser.parse_args()

    config = QLoRAConfig(
        num_epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.learning_rate,
    )

    # Load data
    dataset = load_training_data(args.dataset, args.max_samples)

    # Setup model
    model, tokenizer = setup_model_and_tokenizer(args.model, config)

    # Train
    train(model, tokenizer, dataset, config, args.output)

    logger.info("Fine-tuning complete.")


if __name__ == "__main__":
    main()
