"""
Classic BB84 Protocol
Standard BB84 without decoy-state
"""

import numpy as np
from typing import List, Tuple
from dataclasses import dataclass, field

from .bb84_base import BB84Base, ProtocolResult
from ..physics.photon_source import WeakCoherentPulse, PulseType
from ..physics.detector import DetectionResult


@dataclass
class ClassicBB84Result(ProtocolResult):
    """Result specific to classic BB84"""
    pass


class ClassicBB84(BB84Base):
    """
    Classic BB84 Protocol.
    
    Uses single intensity (signal) for all pulses.
    Vulnerable to PNS attacks when multi-photon pulses are present.
    """
    
    def __init__(self, **kwargs):
        """
        Initialize Classic BB84.
        
        All arguments passed to BB84Base.
        """
        super().__init__(**kwargs)
        self.protocol_name = "Classic BB84"
    
    def generate_pulse_type(self) -> PulseType:
        """
        Classic BB84 only uses signal pulses.
        
        Returns:
            PulseType.SIGNAL
        """
        return PulseType.SIGNAL
    
    def run(self) -> ClassicBB84Result:
        """
        Run the Classic BB84 protocol.
        
        Steps:
        1. Alice prepares pulses (always signal)
        2. Channel transmission
        3. Bob measures
        4. Basis sifting
        5. QBER calculation
        
        Returns:
            ClassicBB84Result
        """
        alice_bases = []
        alice_bits = []
        
        bob_bases = []
        bob_bits = []
        detection_indices = []
        
        signal_pulses = 0
        signal_detections = 0
        
        for i in range(self.n_pulses):
            pulse_type = self.generate_pulse_type()
            
            alice_basis, alice_bit, pulse = self.alice_prepare_pulse(pulse_type)
            
            if pulse_type == PulseType.SIGNAL:
                signal_pulses += 1
            
            alice_bases.append(alice_basis)
            alice_bits.append(alice_bit)
            
            channel_result = self.channel.transmit(pulse)
            
            measurement = self.bob_measure(channel_result)
            
            if measurement.detection == DetectionResult.CLICK:
                bob_bases.append(measurement.basis)
                bob_bits.append(measurement.bit)
                detection_indices.append(i)
                
                if pulse_type == PulseType.SIGNAL:
                    signal_detections += 1
        
        sifted_alice, sifted_bob = self.basis_sifting(
            alice_bases, alice_bits, bob_bases, bob_bits, detection_indices
        )
        
        qber = self.calculate_qber(sifted_alice, sifted_bob)
        gain = len(sifted_bob) / self.n_pulses
        
        return ClassicBB84Result(
            raw_key_length=signal_pulses,
            sifted_key_length=len(sifted_alice),
            final_key_length=len(sifted_alice),
            
            alice_bits=alice_bits,
            alice_bases=alice_bases,
            
            bob_bits=bob_bits,
            bob_bases=bob_bases,
            
            qber=qber,
            gain=gain,
            
            signal_detections=signal_detections,
            signal_pulses=signal_pulses,
            
            error_count=int(qber * len(sifted_alice)) if len(sifted_alice) > 0 else 0,
        )
    
    def simulate_asymptotic(self) -> dict:
        """
        Calculate asymptotic (theoretical) values.
        
        Returns:
            Dictionary with asymptotic results
        """
        transmittance = self.channel.transmittance
        
        p_signal = 1 - np.exp(-self.signal_intensity * transmittance * self.detector.eta)
        p_dark = self.detector.p_dark
        
        gain = p_signal + p_dark - p_signal * p_dark
        
        qber = self.detector.e_d
        
        return {
            'gain': gain,
            'qber': qber,
            'signal_gain': gain,
            'decoy_gain': 0,
            'vacuum_gain': 0,
        }
