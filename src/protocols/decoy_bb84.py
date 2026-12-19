"""
Decoy-State BB84 Protocol
BB84 with decoy states for PNS attack detection
"""

import numpy as np
from typing import List, Tuple, Dict
from dataclasses import dataclass, field

from .bb84_base import BB84Base, ProtocolResult
from ..physics.photon_source import WeakCoherentPulse, PulseType
from ..physics.detector import DetectionResult


@dataclass
class DecoyBB84Result(ProtocolResult):
    """Result specific to decoy-state BB84"""
    signal_gain: float = 0.0
    decoy_gain: float = 0.0
    vacuum_gain: float = 0.0
    
    signal_qber: float = 0.0
    decoy_qber: float = 0.0
    
    estimated_single_photon_gain: float = 0.0
    estimated_single_photon_error: float = 0.0
    
    pns_detected: bool = False
    pns_evidence: float = 0.0


class DecoyBB84(BB84Base):
    """
    Decoy-State BB84 Protocol.
    
    Uses three intensities:
    - Signal (μ): Main key generation
    - Decoy (ν): Security check
    - Vacuum (0): Background measurement
    
    Allows detection of PNS attacks by comparing gains and errors
    between signal and decoy states.
    """
    
    def __init__(
        self,
        signal_prob: float = 0.7,
        decoy_prob: float = 0.2,
        vacuum_prob: float = 0.1,
        **kwargs
    ):
        """
        Initialize Decoy BB84.
        
        Args:
            signal_prob: Probability of sending signal pulse
            decoy_prob: Probability of sending decoy pulse
            vacuum_prob: Probability of sending vacuum pulse
            **kwargs: Arguments for BB84Base
        """
        super().__init__(**kwargs)
        
        self.signal_prob = signal_prob
        self.decoy_prob = decoy_prob
        self.vacuum_prob = vacuum_prob
        
        self.protocol_name = "Decoy-State BB84"
        
        if not np.isclose(signal_prob + decoy_prob + vacuum_prob, 1.0):
            raise ValueError("Pulse probabilities must sum to 1")
    
    def generate_pulse_type(self) -> PulseType:
        """
        Randomly select pulse type based on probabilities.
        
        Returns:
            PulseType (SIGNAL, DECOY, or VACUUM)
        """
        rand = self._rng.random()
        
        if rand < self.signal_prob:
            return PulseType.SIGNAL
        elif rand < self.signal_prob + self.decoy_prob:
            return PulseType.DECOY
        else:
            return PulseType.VACUUM
    
    def run(self) -> DecoyBB84Result:
        """
        Run the Decoy-State BB84 protocol.
        
        Steps:
        1. Alice prepares pulses (signal/decoy/vacuum)
        2. Channel transmission
        3. Bob measures (blind to pulse type)
        4. Public discussion: Alice reveals pulse types
        5. Signal pulses → key generation
        6. Decoy + vacuum → security analysis
        7. PNS detection analysis
        
        Returns:
            DecoyBB84Result
        """
        alice_bases = []
        alice_bits = []
        alice_pulse_types = []
        
        bob_bases = []
        bob_bits = []
        bob_pulse_types = []
        
        signal_pulses = 0
        decoy_pulses = 0
        vacuum_pulses = 0
        
        signal_detections = 0
        decoy_detections = 0
        vacuum_detections = 0
        
        signal_errors = 0
        decoy_errors = 0
        
        for i in range(self.n_pulses):
            pulse_type = self.generate_pulse_type()
            
            alice_basis, alice_bit, pulse = self.alice_prepare_pulse(pulse_type)
            
            if pulse_type == PulseType.SIGNAL:
                signal_pulses += 1
            elif pulse_type == PulseType.DECOY:
                decoy_pulses += 1
            else:
                vacuum_pulses += 1
            
            alice_bases.append(alice_basis)
            alice_bits.append(alice_bit)
            alice_pulse_types.append(pulse_type)
            
            channel_result = self.channel.transmit(pulse)
            
            measurement = self.bob_measure(channel_result)
            
            if measurement.detection == DetectionResult.CLICK:
                bob_bases.append(measurement.basis)
                bob_bits.append(measurement.bit)
                bob_pulse_types.append(pulse_type)
                
                if pulse_type == PulseType.SIGNAL:
                    signal_detections += 1
                    if measurement.bit is not None and measurement.bit != alice_bit:
                        signal_errors += 1
                elif pulse_type == PulseType.DECOY:
                    decoy_detections += 1
                    if measurement.bit is not None and measurement.bit != alice_bit:
                        decoy_errors += 1
                else:
                    vacuum_detections += 1
        
        detection_indices = []
        
        for i, pulse_type in enumerate(alice_pulse_types):
            if i < len(bob_pulse_types):
                detection_indices.append(i)
        
        signal_sifted_alice, signal_sifted_bob = self._extract_signal_bits(
            alice_bases, alice_bits, alice_pulse_types,
            bob_bases, bob_bits, bob_pulse_types
        )
        
        decoy_sifted_alice, decoy_sifted_bob = self._extract_decoy_bits(
            alice_bases, alice_bits, alice_pulse_types,
            bob_bases, bob_bits, bob_pulse_types
        )
        
        signal_qber = self.calculate_qber(signal_sifted_alice, signal_sifted_bob)
        decoy_qber = self.calculate_qber(decoy_sifted_alice, decoy_sifted_bob)
        
        signal_gain = signal_detections / signal_pulses if signal_pulses > 0 else 0
        decoy_gain = decoy_detections / decoy_pulses if decoy_pulses > 0 else 0
        vacuum_gain = vacuum_detections / vacuum_pulses if vacuum_pulses > 0 else 0
        
        q_1, e_1 = self._estimate_single_photon_params(
            signal_gain, decoy_gain, signal_qber, decoy_qber
        )
        
        pns_detected, pns_evidence = self._detect_pns_attack(
            signal_gain, decoy_gain, vacuum_gain
        )
        
        total_sifted = len(signal_sifted_alice)
        gain = total_sifted / self.n_pulses
        
        return DecoyBB84Result(
            raw_key_length=signal_pulses,
            sifted_key_length=total_sifted,
            final_key_length=total_sifted,
            
            alice_bits=alice_bits,
            alice_bases=alice_bases,
            
            bob_bits=bob_bits,
            bob_bases=bob_bases,
            
            qber=signal_qber,
            gain=gain,
            
            signal_detections=signal_detections,
            decoy_detections=decoy_detections,
            vacuum_detections=vacuum_detections,
            
            signal_pulses=signal_pulses,
            decoy_pulses=decoy_pulses,
            vacuum_pulses=vacuum_pulses,
            
            error_count=signal_errors,
            
            signal_gain=signal_gain,
            decoy_gain=decoy_gain,
            vacuum_gain=vacuum_gain,
            
            signal_qber=signal_qber,
            decoy_qber=decoy_qber,
            
            estimated_single_photon_gain=q_1,
            estimated_single_photon_error=e_1,
            
            pns_detected=pns_detected,
            pns_evidence=pns_evidence,
        )
    
    def _extract_signal_bits(
        self,
        alice_bases: List[int], alice_bits: List[int], alice_types: List[PulseType],
        bob_bases: List[int], bob_bits: List[int], bob_types: List[PulseType]
    ) -> Tuple[List[int], List[int]]:
        """Extract bits from signal pulses where both Alice and Bob chose same basis"""
        signal_alice = []
        signal_bob = []
        
        alice_idx = 0
        for i, alice_type in enumerate(alice_types):
            if alice_type != PulseType.SIGNAL:
                continue
            
            for j, bob_type in enumerate(bob_types):
                if bob_type == PulseType.SIGNAL and alice_idx == j:
                    if alice_bases[i] == bob_bases[j]:
                        signal_alice.append(alice_bits[i])
                        signal_bob.append(bob_bits[j])
                    break
            alice_idx += 1
        
        return signal_alice, signal_bob
    
    def _extract_decoy_bits(
        self,
        alice_bases: List[int], alice_bits: List[int], alice_types: List[PulseType],
        bob_bases: List[int], bob_bits: List[int], bob_types: List[PulseType]
    ) -> Tuple[List[int], List[int]]:
        """Extract bits from decoy pulses for analysis"""
        decoy_alice = []
        decoy_bob = []
        
        alice_idx = 0
        for i, alice_type in enumerate(alice_types):
            if alice_type != PulseType.DECOY:
                continue
            
            for j, bob_type in enumerate(bob_types):
                if bob_type == PulseType.DECOY and alice_idx == j:
                    if alice_bases[i] == bob_bases[j]:
                        decoy_alice.append(alice_bits[i])
                        decoy_bob.append(bob_bits[j])
                    break
            alice_idx += 1
        
        return decoy_alice, decoy_bob
    
    def _estimate_single_photon_params(
        self,
        signal_gain: float,
        decoy_gain: float,
        signal_qber: float,
        decoy_qber: float
    ) -> Tuple[float, float]:
        """
        Estimate single-photon gain and error rate.
        
        Using decoy-state analysis:
        Y_1 >= (μ / (μν - ν²)) * (Q_ν * e^ν - Q_μ * (ν²/μ²) * e^μ)
        
        Args:
            signal_gain: Q_μ
            decoy_gain: Q_ν
            signal_qber: E_μ
            decoy_qber: E_ν
            
        Returns:
            Tuple of (estimated single-photon gain, estimated single-photon error)
        """
        mu = self.signal_intensity
        nu = self.decoy_intensity
        
        if mu <= nu:
            return 0.0, 0.0
        
        p1_mu = mu * np.exp(-mu)
        p1_nu = nu * np.exp(-nu)
        
        term1 = decoy_gain * np.exp(nu)
        term2 = signal_gain * (nu ** 2 / mu ** 2) * np.exp(mu)
        
        y1 = (mu / (mu * nu - nu ** 2)) * max(0, term1 - term2)
        
        q1 = p1_mu * y1
        
        e1 = (signal_gain * signal_qber) / max(q1, 1e-15)
        e1 = min(e1, 0.5)
        
        return q1, e1
    
    def _detect_pns_attack(
        self,
        signal_gain: float,
        decoy_gain: float,
        vacuum_gain: float
    ) -> Tuple[bool, float]:
        """
        Detect potential PNS attack.
        
        PNS attack causes anomalous gains for different intensities.
        
        Args:
            signal_gain: Gain for signal pulses
            decoy_gain: Gain for decoy pulses
            vacuum_gain: Gain for vacuum pulses
            
        Returns:
            Tuple of (detected, evidence_score)
        """
        expected_ratio = (self.signal_intensity / self.decoy_intensity)
        
        if decoy_gain > 0:
            observed_ratio = signal_gain / decoy_gain
            
            deviation = abs(observed_ratio - expected_ratio) / expected_ratio
            
            threshold = 0.3
            
            evidence = deviation
            detected = deviation > threshold
            
            return detected, evidence
        
        return False, 0.0
    
    def simulate_asymptotic(self) -> dict:
        """
        Calculate asymptotic (theoretical) values.
        
        Returns:
            Dictionary with asymptotic results
        """
        transmittance = self.channel.transmittance
        eta = self.detector.eta
        
        def gain_calc(intensity):
            p_signal = 1 - np.exp(-intensity * transmittance * eta)
            p_dark = self.detector.p_dark
            return p_signal + p_dark - p_signal * p_dark
        
        signal_gain = gain_calc(self.signal_intensity)
        decoy_gain = gain_calc(self.decoy_intensity)
        vacuum_gain = gain_calc(0)
        
        return {
            'gain': signal_gain,
            'qber': self.detector.e_d,
            'signal_gain': signal_gain,
            'decoy_gain': decoy_gain,
            'vacuum_gain': vacuum_gain,
        }
