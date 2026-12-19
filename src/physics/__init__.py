"""Physics module - Quantum channel components"""

from .photon_source import WeakCoherentPulse, PhotonSource
from .quantum_channel import QuantumChannel
from .detector import ThresholdDetector

__all__ = [
    "WeakCoherentPulse",
    "PhotonSource",
    "QuantumChannel",
    "ThresholdDetector",
]
