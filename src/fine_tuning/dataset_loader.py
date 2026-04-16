"""
Net-GPT: Fine-Tuning Dataset Loader
Custom dataset class for loading Net-GPT formatted training data
into the HuggingFace/TRL training pipeline.

Reference: Figure 3 — Data format specification
Paper: Net-GPT (IEEE/ACM SEC 2023)
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional

from torch.utils.data import Dataset

logger = logging.getLogger(__name__)


class NetGPTDataset(Dataset):
    """
    Custom dataset for Net-GPT fine-tuning.

    Loads JSON-formatted training data and converts each entry
    to the prompt-completion format expected by the causal LM trainer.

    The format follows Figure 3 of the paper:
      #Previous_Packet → #Context → ### → #Predicted_Packet
    """

    def __init__(
        self,
        filepath: str,
        max_samples: Optional[int] = None,
        tokenizer=None,
        max_length: int = 512,
    ):
        """
        Initialize the dataset.

        Args:
            filepath: Path to the processed JSON training file.
            max_samples: Maximum number of samples to load.
            tokenizer: HuggingFace tokenizer for encoding.
            max_length: Maximum sequence length.
        """
        self.tokenizer = tokenizer
        self.max_length = max_length

        with open(filepath) as f:
            data = json.load(f)

        if max_samples:
            data = data[:max_samples]

        self.entries = data
        logger.info(
            "Loaded %d training entries from %s", len(self.entries), filepath,
        )

    def __len__(self) -> int:
        return len(self.entries)

    def __getitem__(self, idx: int) -> Dict:
        entry = self.entries[idx]
        text = self._format_entry(entry)

        if self.tokenizer:
            encoded = self.tokenizer(
                text,
                truncation=True,
                max_length=self.max_length,
                padding="max_length",
                return_tensors="pt",
            )
            return {
                "input_ids": encoded["input_ids"].squeeze(),
                "attention_mask": encoded["attention_mask"].squeeze(),
                "labels": encoded["input_ids"].squeeze(),
            }

        return {"text": text}

    @staticmethod
    def _format_entry(entry: Dict) -> str:
        """Convert a training entry to prompt-completion text."""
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

    def get_statistics(self) -> Dict:
        """Return dataset statistics."""
        return {
            "num_entries": len(self.entries),
            "avg_text_length": sum(
                len(self._format_entry(e)) for e in self.entries
            ) / max(len(self.entries), 1),
        }
