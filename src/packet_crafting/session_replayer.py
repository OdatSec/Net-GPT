"""
Net-GPT: Session Replayer
Replays TCP sessions using Scapy for testing and validation.

Reference: Section 5 — Evaluation methodology
Paper: Net-GPT (IEEE/ACM SEC 2023)

⚠️  AUTHORIZED LAB USE ONLY — See SECURITY.md
"""

import json
import logging
import time
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

try:
    from scapy.all import IP, TCP, send, wrpcap
    SCAPY_AVAILABLE = True
except ImportError:
    SCAPY_AVAILABLE = False


def replay_session(
    session_packets: List[Dict[str, str]],
    interface: str = "eth0",
    delay: float = 0.1,
    dry_run: bool = True,
) -> Dict:
    """
    Replay a sequence of TCP packets representing a session.

    Args:
        session_packets: Ordered list of packet dictionaries.
        interface: Network interface for injection.
        delay: Inter-packet delay in seconds.
        dry_run: If True, log only without actual injection.

    Returns:
        Replay statistics.
    """
    stats = {
        "total_packets": len(session_packets),
        "sent_packets": 0,
        "failed_packets": 0,
        "total_time": 0.0,
    }

    start = time.time()

    for i, pkt_dict in enumerate(session_packets):
        if dry_run:
            logger.debug(
                "[DRY RUN] Packet %d: %s:%s → %s:%s [%s]",
                i,
                pkt_dict.get("Src_IP", "?"),
                pkt_dict.get("Src_Port", "?"),
                pkt_dict.get("Dst_IP", "?"),
                pkt_dict.get("Dst_Port", "?"),
                pkt_dict.get("Flag", "?"),
            )
            stats["sent_packets"] += 1
        elif SCAPY_AVAILABLE:
            try:
                pkt = (
                    IP(
                        src=pkt_dict.get("Src_IP", "0.0.0.0"),
                        dst=pkt_dict.get("Dst_IP", "0.0.0.0"),
                    ) /
                    TCP(
                        sport=int(pkt_dict.get("Src_Port", 0)),
                        dport=int(pkt_dict.get("Dst_Port", 0)),
                        flags=pkt_dict.get("Flag", "A"),
                        seq=int(pkt_dict.get("Seq", 0)),
                        ack=int(pkt_dict.get("Ack", 0)),
                    )
                )
                send(pkt, iface=interface, verbose=False)
                stats["sent_packets"] += 1
            except Exception as e:
                logger.error("Failed to send packet %d: %s", i, e)
                stats["failed_packets"] += 1
        else:
            logger.error("Scapy not available for session replay")
            break

        if delay > 0:
            time.sleep(delay)

    stats["total_time"] = round(time.time() - start, 3)
    logger.info(
        "Session replay complete: %d/%d packets in %.3fs",
        stats["sent_packets"], stats["total_packets"], stats["total_time"],
    )
    return stats
