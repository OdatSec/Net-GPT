"""
Net-GPT: Session Parser
Parses structured TCP sessions from raw tshark output and validates
packet integrity for fine-tuning data preparation.

Reference: Section 4.2 — Fine-tuning A Model
Paper: Net-GPT (IEEE/ACM SEC 2023)
"""

import json
import logging
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class TCPPacket:
    """Represents a single TCP packet with all fields used by Net-GPT."""

    Src_IP: str
    Dst_IP: str
    Src_Port: str
    Dst_Port: str
    Flag: str
    Seq: str
    Ack: str
    Length: str

    def to_dict(self) -> Dict[str, str]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, str]) -> "TCPPacket":
        return cls(**{k: str(v) for k, v in d.items()})

    def is_signaling(self) -> bool:
        """
        Check if this packet is a signaling/control packet (no data payload).
        These should be excluded from fine-tuning per Section 5.1 error analysis.
        """
        flags = self.Flag.upper()
        no_payload = self.Length in ("0", "")
        is_control = any(f in flags for f in ["SYN", "FIN", "RST"])
        return no_payload and is_control


@dataclass
class TCPSession:
    """Represents a TCP session as an ordered sequence of packets."""

    session_id: str
    source: str
    destination: str
    packets: List[TCPPacket]

    @property
    def packet_count(self) -> int:
        return len(self.packets)

    @property
    def data_packets(self) -> List[TCPPacket]:
        """Return only non-signaling packets suitable for fine-tuning."""
        return [p for p in self.packets if not p.is_signaling()]

    def to_training_pairs(self) -> List[Dict]:
        """
        Generate fine-tuning pairs from this session.
        Uses consecutive data packets as (previous, predicted) pairs.
        """
        data_pkts = self.data_packets
        pairs = []
        for i in range(1, len(data_pkts)):
            pairs.append({
                "#Previous_Packet": data_pkts[i - 1].to_dict(),
                "#Predicted_Packet": data_pkts[i].to_dict(),
                "#Context": f"TCP_SESSION_ID:{self.session_id}",
            })
        return pairs


def validate_session(session: TCPSession, min_packets: int = 2) -> bool:
    """
    Validate that a session has enough data packets for training.

    Args:
        session: TCP session to validate.
        min_packets: Minimum data packets required.

    Returns:
        True if session is valid for fine-tuning.
    """
    if session.packet_count < min_packets:
        return False
    if len(session.data_packets) < min_packets:
        return False
    return True


def load_sessions_from_json(
    filepath: str,
) -> List[TCPSession]:
    """
    Load pre-processed sessions from a JSON file.

    Args:
        filepath: Path to the JSON file containing session data.

    Returns:
        List of validated TCPSession objects.
    """
    path = Path(filepath)
    with open(path) as f:
        data = json.load(f)

    sessions = []
    for entry in data:
        pkts = [TCPPacket.from_dict(p) for p in entry.get("packets", [])]
        session = TCPSession(
            session_id=entry.get("session_id", "unknown"),
            source=entry.get("source", ""),
            destination=entry.get("destination", ""),
            packets=pkts,
        )
        if validate_session(session):
            sessions.append(session)

    logger.info("Loaded %d valid sessions from %s", len(sessions), filepath)
    return sessions
