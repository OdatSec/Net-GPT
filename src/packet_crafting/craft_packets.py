"""
Net-GPT: Scapy Packet Crafter
Constructs injectable TCP packets from LLM predictions using Scapy.

Reference: Section 4.2 — Packet generation pipeline
Paper: Net-GPT (IEEE/ACM SEC 2023)

⚠️  AUTHORIZED LAB USE ONLY — See SECURITY.md
"""

import argparse
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

try:
    from scapy.all import IP, TCP, Ether, send, sendp, wrpcap
    SCAPY_AVAILABLE = True
except ImportError:
    SCAPY_AVAILABLE = False
    logger.warning("Scapy not available. Install with: pip install scapy")


# ────────────────────────────────────────────────────────────────────
# Flag Parsing
# ────────────────────────────────────────────────────────────────────

FLAG_MAP = {
    "FIN": "F",
    "SYN": "S",
    "RST": "R",
    "PSH": "P",
    "ACK": "A",
    "URG": "U",
    "ECE": "E",
    "CWR": "C",
}


def parse_flags(flag_str: str) -> str:
    """
    Convert human-readable TCP flags to Scapy flag format.

    Examples:
        "ACK" → "A"
        "ACK PSH" → "PA"
        "SYN ACK" → "SA"

    Args:
        flag_str: Space-separated flag names from LLM prediction.

    Returns:
        Scapy-compatible flag string.
    """
    flags = ""
    for flag_name in flag_str.upper().split():
        flag_name = flag_name.strip()
        if flag_name in FLAG_MAP:
            flags += FLAG_MAP[flag_name]
    return flags if flags else "A"  # Default to ACK


# ────────────────────────────────────────────────────────────────────
# Packet Construction
# ────────────────────────────────────────────────────────────────────

def craft_packet(prediction: Dict[str, str]) -> Optional["Packet"]:
    """
    Construct a Scapy TCP packet from LLM-predicted fields.

    Maps the 8 fields predicted by Net-GPT to Scapy layers:
      - IP layer: src/dst addresses
      - TCP layer: ports, flags, sequence/ack numbers

    Args:
        prediction: Dictionary with Src_IP, Dst_IP, Src_Port, Dst_Port,
                    Flag, Seq, Ack, Length fields.

    Returns:
        Scapy packet ready for injection, or None on error.
    """
    if not SCAPY_AVAILABLE:
        logger.error("Scapy is required for packet crafting")
        return None

    try:
        packet = (
            IP(
                src=prediction.get("Src_IP", "0.0.0.0"),
                dst=prediction.get("Dst_IP", "0.0.0.0"),
            ) /
            TCP(
                sport=int(prediction.get("Src_Port", 0)),
                dport=int(prediction.get("Dst_Port", 0)),
                flags=parse_flags(prediction.get("Flag", "ACK")),
                seq=int(prediction.get("Seq", 0)),
                ack=int(prediction.get("Ack", 0)),
            )
        )
        return packet

    except (ValueError, TypeError) as e:
        logger.error("Failed to craft packet: %s", e)
        return None


def craft_batch(predictions: List[Dict[str, str]]) -> List:
    """
    Craft multiple packets from a batch of predictions.

    Args:
        predictions: List of prediction dictionaries.

    Returns:
        List of Scapy packets (skipping failures).
    """
    packets = []
    for pred in predictions:
        pkt = craft_packet(pred)
        if pkt:
            packets.append(pkt)

    logger.info("Crafted %d/%d packets", len(packets), len(predictions))
    return packets


# ────────────────────────────────────────────────────────────────────
# Injection
# ────────────────────────────────────────────────────────────────────

def inject_packets(
    packets: List,
    interface: str = "eth0",
    delay: float = 0.0,
    dry_run: bool = True,
) -> int:
    """
    Inject crafted packets onto the network.

    Args:
        packets: List of Scapy packets to inject.
        interface: Network interface for injection.
        delay: Delay between packets in seconds.
        dry_run: If True, only log packets without sending.

    Returns:
        Number of packets injected.
    """
    if dry_run:
        logger.info("[DRY RUN] Would inject %d packets on %s", len(packets), interface)
        for i, pkt in enumerate(packets):
            logger.debug("[DRY RUN] Packet %d: %s", i, pkt.summary())
        return len(packets)

    if not SCAPY_AVAILABLE:
        logger.error("Scapy required for packet injection")
        return 0

    injected = 0
    for pkt in packets:
        try:
            send(pkt, iface=interface, verbose=False)
            injected += 1
        except Exception as e:
            logger.error("Injection failed for packet: %s", e)

    logger.info("Injected %d/%d packets on %s", injected, len(packets), interface)
    return injected


def save_to_pcap(packets: List, output_path: str) -> None:
    """
    Save crafted packets to a PCAP file for offline analysis.

    Args:
        packets: List of Scapy packets.
        output_path: Destination PCAP file path.
    """
    if not SCAPY_AVAILABLE:
        logger.error("Scapy required for PCAP export")
        return

    wrpcap(output_path, packets)
    logger.info("Saved %d packets to %s", len(packets), output_path)


# ────────────────────────────────────────────────────────────────────
# CLI
# ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Net-GPT Packet Crafter — Build injectable packets from LLM predictions",
    )
    parser.add_argument(
        "--predictions", "-p", required=True,
        help="Path to predictions JSON from predict.py",
    )
    parser.add_argument(
        "--interface", "-i", default="eth0",
        help="Network interface for injection (default: eth0)",
    )
    parser.add_argument(
        "--output-pcap", default=None,
        help="Save crafted packets to PCAP file instead of injecting",
    )
    parser.add_argument(
        "--inject", action="store_true",
        help="Actually inject packets (default: dry run)",
    )

    args = parser.parse_args()

    # Load predictions
    with open(args.predictions) as f:
        results = json.load(f)

    predictions = [
        r["prediction"] for r in results
        if r.get("prediction") is not None
    ]

    logger.info("Loaded %d valid predictions", len(predictions))

    # Craft packets
    packets = craft_batch(predictions)

    if args.output_pcap:
        save_to_pcap(packets, args.output_pcap)
    else:
        inject_packets(
            packets,
            interface=args.interface,
            dry_run=not args.inject,
        )


if __name__ == "__main__":
    main()
