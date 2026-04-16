"""
Net-GPT: PCAP Extractor
Extracts TCP sessions from PCAP files and converts them to the structured
JSON format required for LLM fine-tuning.

Reference: Section 4.2 — Fine-tuning A Model
Paper: Net-GPT (IEEE/ACM SEC 2023)
"""

import argparse
import json
import logging
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ────────────────────────────────────────────────────────────────────
# Constants
# ────────────────────────────────────────────────────────────────────

TCP_FIELDS = [
    "ip.src", "ip.dst", "tcp.srcport", "tcp.dstport",
    "tcp.flags", "tcp.seq", "tcp.ack", "tcp.len",
]
FIELD_NAMES = [
    "Src_IP", "Dst_IP", "Src_Port", "Dst_Port",
    "Flag", "Seq", "Ack", "Length",
]
TSHARK_DISPLAY_FILTER = "tcp"


# ────────────────────────────────────────────────────────────────────
# tshark Interface
# ────────────────────────────────────────────────────────────────────

def extract_packets_tshark(
    pcap_path: str,
    max_packets: Optional[int] = None,
) -> List[Dict[str, str]]:
    """
    Extract TCP packet fields from a PCAP file using tshark.

    Args:
        pcap_path: Path to the input PCAP file.
        max_packets: Maximum number of packets to extract (None = all).

    Returns:
        List of dictionaries, each representing a TCP packet with
        standardized field names.
    """
    cmd = [
        "tshark", "-r", pcap_path,
        "-Y", TSHARK_DISPLAY_FILTER,
        "-T", "fields",
    ]
    for field in TCP_FIELDS:
        cmd.extend(["-e", field])

    if max_packets:
        cmd.extend(["-c", str(max_packets)])

    logger.info("Running tshark: %s", " ".join(cmd))

    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, check=True, timeout=600,
        )
    except FileNotFoundError:
        logger.error("tshark not found. Install Wireshark: https://wireshark.org")
        sys.exit(1)
    except subprocess.TimeoutExpired:
        logger.error("tshark extraction timed out after 600s.")
        sys.exit(1)

    packets = []
    for line in result.stdout.strip().split("\n"):
        if not line.strip():
            continue
        values = line.split("\t")
        if len(values) != len(FIELD_NAMES):
            continue
        packet = dict(zip(FIELD_NAMES, values))
        packets.append(packet)

    logger.info("Extracted %d TCP packets from %s", len(packets), pcap_path)
    return packets


# ────────────────────────────────────────────────────────────────────
# Session Grouping
# ────────────────────────────────────────────────────────────────────

def _session_key(packet: Dict[str, str]) -> str:
    """Generate a bidirectional session key from a packet."""
    endpoints = sorted([
        f"{packet['Src_IP']}:{packet['Src_Port']}",
        f"{packet['Dst_IP']}:{packet['Dst_Port']}",
    ])
    return f"{endpoints[0]}<->{endpoints[1]}"


def group_into_sessions(
    packets: List[Dict[str, str]],
) -> Dict[str, List[Dict[str, str]]]:
    """
    Group packets into TCP sessions by source/destination pairs.

    Args:
        packets: List of parsed packet dictionaries.

    Returns:
        Dictionary mapping session keys to ordered packet lists.
    """
    sessions: Dict[str, List[Dict[str, str]]] = {}
    for pkt in packets:
        key = _session_key(pkt)
        sessions.setdefault(key, []).append(pkt)

    logger.info(
        "Grouped %d packets into %d sessions", len(packets), len(sessions),
    )
    return sessions


# ────────────────────────────────────────────────────────────────────
# Fine-Tuning Format
# ────────────────────────────────────────────────────────────────────

def format_for_finetuning(
    sessions: Dict[str, List[Dict[str, str]]],
) -> List[Dict]:
    """
    Convert grouped sessions into the Net-GPT fine-tuning format.

    Each entry contains:
      - #Previous_Packet: the preceding packet in the session
      - #Predicted_Packet: the packet the model should learn to predict
      - #Context: session identifier

    Reference: Figure 3 in the paper.

    Args:
        sessions: Grouped TCP sessions.

    Returns:
        List of training entries in Net-GPT format.
    """
    entries = []
    for session_id, (session_key, pkts) in enumerate(sessions.items()):
        for i in range(1, len(pkts)):
            entry = {
                "#Previous_Packet": pkts[i - 1],
                "#Predicted_Packet": pkts[i],
                "#Context": f"TCP_SESSION_ID:{session_id}",
            }
            entries.append(entry)

    logger.info("Generated %d fine-tuning entries", len(entries))
    return entries


# ────────────────────────────────────────────────────────────────────
# Main
# ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Net-GPT PCAP Extractor — Convert PCAP files to fine-tuning JSON",
    )
    parser.add_argument(
        "--input", "-i", required=True,
        help="Path to input PCAP file",
    )
    parser.add_argument(
        "--output", "-o", required=True,
        help="Path to output JSON file",
    )
    parser.add_argument(
        "--max-packets", "-n", type=int, default=None,
        help="Maximum packets to extract (default: all)",
    )
    args = parser.parse_args()

    # Validate input
    input_path = Path(args.input)
    if not input_path.exists():
        logger.error("Input file not found: %s", args.input)
        sys.exit(1)

    # Extract → Group → Format
    packets = extract_packets_tshark(args.input, args.max_packets)
    sessions = group_into_sessions(packets)
    entries = format_for_finetuning(sessions)

    # Write output
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(entries, f, indent=2)

    logger.info("Wrote %d entries to %s", len(entries), args.output)
    logger.info(
        "Stats: %d packets | %d sessions | %d training pairs",
        len(packets), len(sessions), len(entries),
    )


if __name__ == "__main__":
    main()
