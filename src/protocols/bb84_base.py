"""
BB84 Base Protocol
Common functionality for BB84 variants
"""

import numpy as np
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict
from abc import ABC, abstractmethod

from ..physics.photon_source import WeakCoherentPulse, PulseType
from ..physics.quantum_channel import QuantumChannel
from ..physics.detector import ThresholdDetector, DetectionResult, MeasurementResult


@dataclass
class ProtocolResult:
    """Result of BB84 protocol execution"""
    raw_key_length: int = 0
    sifted_key_length: int = 0
    final_key_length: int = 0
    
    alice_bits: List[int] = field(default_factory=list)
    alice_bases: List[int] = field(default_factory=list)
    
    bob_bits: List[int] = field(default_factory=list)
    bob_bases: List[int] = field(default_factory=list)
    
    qber: float = 0.0
    gain: float = 0.0
    
    signal_detections: int = 0
    decoy_detections: int = 0
    vacuum_detections: int = 0
    
    signal_pulses: int = 0
    decoy_pulses: int = 0
    vacuum_pulses: int = 0
    
    error_count: int = 0
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'raw_key_length': self.raw_key_length,
            'sifted_key_length': self.sifted_key_length,
            'final_key_length': self.final_key_length,
            'qber': self.qber,
            'gain': self.gain,
            'signal_detections': self.signal_detections,
            'decoy_detections': self.decoy_detections,
            'vacuum_detections': self.vacuum_detections,
            'signal_pulses': self.signal_pulses,
            'decoy_pulses': self.decoy_pulses,
            'vacuum_pulses': self.vacuum_pulses,
            'error_count': self.error_count,
        }


class BB84Base(ABC):
    """
    Base class for BB84 protocol implementations.
    
    Provides common functionality for both classic and decoy-state variants.
    """
    
    def __init__(
        self,
        n_pulses: int = 1000000,
        signal_intensity: float = 0.5,
        decoy_intensity: float = 0.1,
        distance_km: float = 50,
        loss_db_per_km: float = 0.2,
        detector_efficiency: float = 0.1,
        dark_count_rate: float = 1e-5,
        detector_error_rate: float = 0.015,
        basis_probability: float = 0.5,
        seed: Optional[int] = None
    ):
        """
        Initialize BB84 protocol.
        
        Args:
            n_pulses: Number of pulses to send
            signal_intensity: Signal intensity (μ)
            decoy_intensity: Decoy intensity (ν)
            distance_km: Channel distance
            loss_db_per_km: Channel loss
            detector_efficiency: Detector efficiency
            dark_count_rate: Dark count rate
            detector_error_rate: Detector error rate
            basis_probability: Probability of choosing X basis
            seed: Random seed
        """
        self.n_pulses = n_pulses
        self.signal_intensity = signal_intensity
        self.decoy_intensity = decoy_intensity
        
        self.source = WeakCoherentPulse(signal_intensity, decoy_intensity)
        self.channel = QuantumChannel(distance_km, loss_db_per_km)
        self.detector = ThresholdDetector(
            efficiency=detector_efficiency,
            dark_count_rate=dark_count_rate,
            detector_error_rate=detector_error_rate
        )
        
        self.p_x = basis_probability
        self.p_z = 1 - basis_probability
        
        if seed is not None:
            self.source.set_seed(seed)
            self.channel.set_seed(seed)
            self.detector.set_seed(seed)
        
        self._rng = np.random.default_rng(seed)
    
    @abstractmethod
    def generate_pulse_type(self) -> PulseType:
        """Generate pulse type for this protocol variant"""
        pass
    
    def alice_prepare_pulse(self, pulse_type: PulseType) -> Tuple:
        """
        Alice prepares a pulse.
        
        Returns:
            Tuple of (basis, bit, pulse)
        """
        basis = 0 if self._rng.random() < self.p_x else 1
        bit = self._rng.integers(0, 2)
        
        pulse = self.source.generate_pulse(pulse_type, basis, bit)
        
        return basis, bit, pulse
    
    def bob_measure(self, channel_result) -> MeasurementResult:
        """
        Bob measures incoming pulse.
        
        Returns:
            MeasurementResult
        """
        return self.detector.detect(
            photon_number=channel_result.photon_number,
            polarization=channel_result.polarization,
            channel_transmittance=self.channel.transmittance
        )
    
    def basis_sifting(
        self,
        alice_bases: List[int],
        alice_bits: List[int],
        bob_bases: List[int],
        bob_bits: List[int],
        detection_indices: Optional[List[int]] = None
    ) -> Tuple[List[int], List[int]]:
        """
        Perform basis sifting.
        
        Only keep bits where Alice and Bob chose the same basis.
        
        Args:
            alice_bases: Alice's basis choices
            alice_bits: Alice's bits
            bob_bases: Bob's basis choices (only for detected pulses)
            bob_bits: Bob's measured bits (only for detected pulses)
            detection_indices: Indices of pulses that Bob detected
            
        Returns:
            Tuple of (sifted_alice_bits, sifted_bob_bits)
        """
        sifted_alice = []
        sifted_bob = []
        
        if detection_indices is None:
            # If no indices provided, assume sequential (legacy behavior)
            min_len = min(len(alice_bases), len(bob_bases))
            detection_indices = list(range(min_len))
        
        for idx, bob_idx in enumerate(detection_indices):
            if bob_idx < len(alice_bases):
                if alice_bases[bob_idx] == bob_bases[idx]:
                    sifted_alice.append(alice_bits[bob_idx])
                    sifted_bob.append(bob_bits[idx])
        
        return sifted_alice, sifted_bob
    
    def calculate_qber(self, alice_bits: List[int], bob_bits: List[int]) -> float:
        """
        Calculate Quantum Bit Error Rate.
        
        QBER = errors / total bits
        """
        if len(alice_bits) == 0:
            return 0.0
        
        errors = sum(1 for a, b in zip(alice_bits, bob_bits) if a != b)
        return errors / len(alice_bits)
    
    def run(self) -> ProtocolResult:
        """
        Run the BB84 protocol.
        
        Returns:
            ProtocolResult
        """
        raise NotImplementedError("Subclasses must implement run()")
    
    def update_distance(self, distance_km: float):
        """Update channel distance"""
        self.channel.update_distance(distance_km)
    
    def get_parameters(self) -> Dict:
        """Get current protocol parameters"""
        return {
            'n_pulses': self.n_pulses,
            'signal_intensity': self.signal_intensity,
            'decoy_intensity': self.decoy_intensity,
            'distance_km': self.channel.distance_km,
            'loss_db_per_km': self.channel.loss_db_per_km,
            'detector_efficiency': self.detector.eta,
            'dark_count_rate': self.detector.p_dark,
            'detector_error_rate': self.detector.e_d,
            'basis_probability': self.p_x,
            'transmittance': self.channel.transmittance,
        }
