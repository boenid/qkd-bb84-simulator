"""
BB84 QKD Simulator with Decoy-State Protocol
Quantum Key Distribution simulation framework
"""

__version__ = "1.0.0"

from .physics import photon_source, quantum_channel, detector
from .protocols import bb84_base, classic_bb84, decoy_bb84
from .attacks import pns_attack, intercept_resend
from .security import gain_analysis, finite_key, secret_key_rate
from .analysis import comparator

__all__ = [
    "photon_source",
    "quantum_channel",
    "detector",
    "bb84_base",
    "classic_bb84",
    "decoy_bb84",
    "pns_attack",
    "intercept_resend",
    "gain_analysis",
    "finite_key",
    "secret_key_rate",
    "comparator",
]
