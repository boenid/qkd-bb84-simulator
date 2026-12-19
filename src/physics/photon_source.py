"""
Photon Source Module
Weak Coherent Pulse (WCP) source for QKD
"""

import numpy as np
import math
from enum import Enum
from dataclasses import dataclass
from typing import Tuple, Optional, List


class PulseType(Enum):
    """Pulse intensity types for decoy-state protocol"""
    SIGNAL = "signal"      # Main key generation
    DECOY = "decoy"        # Security check
    VACUUM = "vacuum"      # Background measurement


@dataclass
class Pulse:
    """Single quantum pulse with intensity and polarization"""
    intensity: float
    photon_number: int
    polarization: Tuple[int, int]  # (basis, bit)
    pulse_type: PulseType
    
    @property
    def mean_photon_number(self) -> float:
        return self.intensity


class WeakCoherentPulse:
    """
    Weak Coherent Pulse source using Poissonian photon number distribution.
    
    The WCP source emits phase-randomized coherent states which can be
    described as a mixture of Fock states with Poisson distribution.
    """
    
    def __init__(self, signal_intensity: float = 0.5, decoy_intensity: float = 0.1):
        """
        Initialize WCP source.
        
        Args:
            signal_intensity: Mean photon number for signal pulses (μ)
            decoy_intensity: Mean photon number for decoy pulses (ν)
        """
        self.mu = signal_intensity
        self.nu = decoy_intensity
        self._rng = np.random.default_rng()
    
    def set_seed(self, seed: int):
        """Set random seed for reproducibility"""
        self._rng = np.random.default_rng(seed)
    
    def photon_number_poisson(self, intensity: float) -> int:
        """
        Sample photon number from Poisson distribution.
        
        P(n|μ) = μ^n * e^(-μ) / n!
        
        Args:
            intensity: Mean photon number (μ or ν)
            
        Returns:
            Actual photon number in the pulse
        """
        return self._rng.poisson(intensity)
    
    def photon_number_distribution(self, intensity: float, max_n: int = 20) -> np.ndarray:
        """
        Calculate Poisson probability distribution.
        
        Args:
            intensity: Mean photon number
            max_n: Maximum photon number to consider
            
        Returns:
            Array of probabilities for n=0 to max_n
        """
        n = np.arange(max_n + 1)
        return (intensity ** n) * np.exp(-intensity) / np.array([math.factorial(i) for i in n])
    
    def generate_pulse(self, pulse_type: PulseType, basis: int, bit: int) -> Pulse:
        """
        Generate a single pulse with given parameters.
        
        Args:
            pulse_type: Type of pulse (signal/decoy/vacuum)
            basis: 0 = Z-basis, 1 = X-basis
            bit: 0 or 1
            
        Returns:
            Pulse object with photon number sampled from Poisson
        """
        if pulse_type == PulseType.SIGNAL:
            intensity = self.mu
        elif pulse_type == PulseType.DECOY:
            intensity = self.nu
        else:  # VACUUM
            intensity = 0.0
        
        photon_number = self.photon_number_poisson(intensity)
        polarization = (basis, bit)
        
        return Pulse(
            intensity=intensity,
            photon_number=photon_number,
            polarization=polarization,
            pulse_type=pulse_type
        )
    
    def generate_pulse_batch(
        self, 
        n_pulses: int,
        signal_prob: float = 0.7,
        decoy_prob: float = 0.2,
        vacuum_prob: float = 0.1
    ) -> list:
        """
        Generate a batch of pulses with random types.
        
        Args:
            n_pulses: Number of pulses to generate
            signal_prob: Probability of signal pulse
            decoy_prob: Probability of decoy pulse
            vacuum_prob: Probability of vacuum pulse
            
        Returns:
            List of Pulse objects
        """
        if not np.isclose(signal_prob + decoy_prob + vacuum_prob, 1.0):
            raise ValueError("Probabilities must sum to 1")
        
        probabilities = [signal_prob, decoy_prob, vacuum_prob]
        pulse_types = [PulseType.SIGNAL, PulseType.DECOY, PulseType.VACUUM]
        
        pulses = []
        for _ in range(n_pulses):
            idx = self._rng.choice(3, p=probabilities)
            pulse_type = pulse_types[idx]
            basis = self._rng.integers(0, 2)
            bit = self._rng.integers(0, 2)
            pulses.append(self.generate_pulse(pulse_type, basis, bit))
        
        return pulses


class PhotonSource:
    """
    Abstract photon source interface.
    Can be extended for different source types (single photon, WCP, etc.)
    """
    
    def __init__(self, intensity: float):
        self.intensity = intensity
    
    def emit(self) -> int:
        """Emit a pulse and return photon number"""
        raise NotImplementedError
    
    def get_multi_photon_probability(self) -> float:
        """Calculate probability of multi-photon emission"""
        raise NotImplementedError


class WCPSource(WeakCoherentPulse):
    """Alias for WeakCoherentPulse for backwards compatibility"""
    pass
