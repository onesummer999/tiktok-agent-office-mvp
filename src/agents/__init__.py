"""Sequential agents, one persona each."""

from src.agents.discovery import DiscoveryAgent
from src.agents.finance import FinanceAgent
from src.agents.legal_security import LegalSecurityAgent
from src.agents.video import VideoAgent
from src.agents.writer import WriterAgent

__all__ = [
    "DiscoveryAgent",
    "VideoAgent",
    "WriterAgent",
    "FinanceAgent",
    "LegalSecurityAgent",
]
