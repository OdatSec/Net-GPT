"""
Net-GPT: JSON Formatter
Converts parsed TCP sessions into the structured fine-tuning format
used by the QLoRA trainer.

Reference: Figure 3 — Data format for fine-tuning
Paper: Net-GPT (IEEE/ACM SEC 2023)
"""

import json
import logging
from pathlib import Path
from typing import Dict, List

logger = logging.getLogger(__name__)


def format_packet_block(packet: Dict[str, str]) -> str:
    """
    Format a packet dictionary as a Net-GPT #BLOCK section.

    Each block follows the <key:value> pair format described in Figure 3.

    Args:
        packet: Dictionary of TCP packet fields.

    Returns:
        Formatted string block.
    """
    lines = []
    for key, value in packet.items():
        lines.append(f"  <{key}:{value}>")
    return "\n".join(lines)


def entry_to_prompt(entry: Dict) -> str:
    """
    Convert a fine-tuning entry to the prompt/completion format
    expected by the LLM trainer.

    Format:
        #Previous_Packet
          <key:value> ...
        #Context
          TCP_SESSION_ID:XXXX
        ###
        #Predicted_Packet
          <key:value> ...

    Args:
        entry: Dictionary with #Previous_Packet, #Predicted_Packet, #Context.

    Returns:
        Formatted prompt-completion string.
    """
    prompt_parts = [
        "#Previous_Packet",
        format_packet_block(entry["#Previous_Packet"]),
        f"#Context",
        f"  {entry['#Context']}",
        "###",
    ]
    completion_parts = [
        "#Predicted_Packet",
        format_packet_block(entry["#Predicted_Packet"]),
    ]
    return "\n".join(prompt_parts) + "\n" + "\n".join(completion_parts)


def format_dataset(
    entries: List[Dict],
    output_format: str = "jsonl",
) -> List[Dict[str, str]]:
    """
    Format fine-tuning entries for model consumption.

    Supports two output formats:
      - 'jsonl': prompt/completion pairs for causal LM training
      - 'json': structured entries for inspection

    Args:
        entries: List of raw fine-tuning entries.
        output_format: Either 'jsonl' or 'json'.

    Returns:
        List of formatted dictionaries.
    """
    formatted = []
    for entry in entries:
        if output_format == "jsonl":
            prompt = entry_to_prompt(entry)
            # Split at ### to create prompt/completion pair
            parts = prompt.split("###\n")
            formatted.append({
                "prompt": parts[0].strip(),
                "completion": parts[1].strip() if len(parts) > 1 else "",
            })
        else:
            formatted.append(entry)

    logger.info(
        "Formatted %d entries in '%s' format", len(formatted), output_format,
    )
    return formatted


def save_dataset(
    entries: List[Dict],
    output_path: str,
    output_format: str = "jsonl",
) -> None:
    """
    Save formatted dataset to disk.

    Args:
        entries: Formatted training entries.
        output_path: Destination file path.
        output_format: 'jsonl' or 'json'.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    formatted = format_dataset(entries, output_format)

    if output_format == "jsonl":
        with open(path, "w") as f:
            for entry in formatted:
                f.write(json.dumps(entry) + "\n")
    else:
        with open(path, "w") as f:
            json.dump(formatted, f, indent=2)

    logger.info("Saved %d entries to %s", len(formatted), path)
