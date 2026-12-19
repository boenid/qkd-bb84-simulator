"""
Intercept-Resend Attack
Eve intercepts, measures, and resends qubits
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Tuple, Optional, List

from ..physics.photon_source import Pulse, PulseType
from ..physics.quantum_channel import ChannelResult


@dataclass
class InterceptResendResult:
    """Result of intercept-resend attack"""
    total_pulses: int = 0
    measured_pulses: int = 0
    blocked_pulses: int = 0
    
    eve_basis: List[int] = field(default_factory=list)
    eve_bits: List[int] = field(default_factory=list)
    
    correct_basis_guesses: int = 0
    wrong_basis_guesses: int = 0
    
    information_gain: float = 0.0
    disturbance: float = 0.0


class InterceptResendAttack:
    """
    Intercept-Resend Attack.
    
    Eve intercepts each pulse:
    1. Measures in random basis
    2. Prepares new qubit based on measurement
    3. Sends to Bob
    
    This introduces disturbance because Eve doesn't know the correct basis.
    """
    
    def __init__(
        self,
        eve_basis_probability: float = 0.5,
        intercept_probability: float = 1.0,
        seed: Optional[int] = None
    ):
        """
        Initialize intercept-resend attack.
        
        Args:
            eve_basis_probability: Probability Eve chooses X basis
            intercept_probability: Fraction of pulses intercepted
            seed: Random seed
        """
        self.p_x = eve_basis_probability
        self.p_z = 1 - eve_basis_probability
        self.intercept_probability = intercept_probability
        
        self._rng = np.random.default_rng(seed)
        
        self._reset_stats()
    
    def _reset_stats(self):
        """Reset attack statistics"""
        self.total_pulses = 0
        self.measured_pulses = 0
        self.blocked_pulses = 0
        self.eve_basis = []
        self.eve_bits = []
        self.correct_basis_guesses = 0
        self.wrong_basis_guesses = 0
    
    def attack_pulse(
        self, 
        pulse: Pulse, 
        alice_basis: int
    ) -> Tuple[Optional[ChannelResult], Optional[Tuple]]:
        """
        Perform intercept-resend attack on a pulse.
        
        Args:
            pulse: Original pulse from Alice
            alice_basis: Alice's chosen basis (for analysis)
            
        Returns:
            Tuple of (resent_pulse, eve_measurement)
            - resent_pulse: Pulse forwarded to Bob (or None if blocked)
            - eve_measurement: (basis, bit) if measured, None if blocked
        """
        self.total_pulses += 1
        
        if self._rng.random() > self.intercept_probability:
            return ChannelResult(
                transmitted=True,
                photon_number=pulse.photon_number,
                polarization_flipped=False,
                polarization=pulse.polarization,
                loss_mode='transmitted'
            ), None
        
        self.measured_pulses += 1
        
        if pulse.photon_number == 0:
            self.blocked_pulses += 1
            return None, None
        
        eve_basis = 0 if self._rng.random() < self.p_x else 1
        
        original_bit = pulse.polarization[1]
        original_basis = pulse.polarization[0]
        
        if eve_basis == original_basis:
            eve_bit = original_bit
            self.correct_basis_guesses += 1
        else:
            eve_bit = self._rng.integers(0, 2)
            self.wrong_basis_guesses += 1
        
        self.eve_basis.append(eve_basis)
        self.eve_bits.append(eve_bit)
        
        resent_polarization = (eve_basis, eve_bit)
        
        resent = ChannelResult(
            transmitted=True,
            photon_number=max(1, pulse.photon_number),
            polarization_flipped=(eve_basis != original_basis or eve_bit != original_bit),
            polarization=resent_polarization,
            loss_mode='transmitted'
        )
        
        eve_measurement = (eve_basis, eve_bit)
        
        return resent, eve_measurement
    
    def attack_batch(
        self, 
        pulses: List[Pulse], 
        alice_bases: List[int]
    ) -> Tuple[List[Optional[ChannelResult]], List[Optional[Tuple]]]:
        """
        Perform attack on batch of pulses.
        
        Args:
            pulses: List of pulses
            alice_bases: List of Alice's bases
            
        Returns:
            Tuple of (resent_pulses, eve_measurements)
        """
        resent = []
        measurements = []
        
        for i, pulse in enumerate(pulses):
            alice_basis = alice_bases[i] if i < len(alice_bases) else 0
            r, m = self.attack_pulse(pulse, alice_basis)
            resent.append(r)
            measurements.append(m)
        
        return resent, measurements
    
    def get_results(self) -> InterceptResendResult:
        """
        Get attack statistics.
        
        Returns:
            InterceptResendResult with statistics
        """
        information_gain = 0
        disturbance = 0
        
        if self.total_pulses > 0:
            correct_basis_rate = self.correct_basis_guesses / self.measured_pulses if self.measured_pulses > 0 else 0
            information_gain = correct_basis_rate * 0.5
            disturbance = 0.25
        
        return InterceptResendResult(
            total_pulses=self.total_pulses,
            measured_pulses=self.measured_pulses,
            blocked_pulses=self.blocked_pulses,
            eve_basis=self.eve_basis,
            eve_bits=self.eve_bits,
            correct_basis_guesses=self.correct_basis_guesses,
            wrong_basis_guesses=self.wrong_basis_guesses,
            information_gain=information_gain,
            disturbance=disturbance
        )
    
    def reset(self):
        """Reset attack state"""
        self._reset_stats()


class AggressiveInterceptResend(InterceptResendAttack):
    """Intercept-resend with higher error rate"""
    
    def __init__(self, error_amplification: float = 2.0, **kwargs):
        super().__init__(**kwargs)
        self.error_amplification = error_amplification
