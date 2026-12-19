"""
Quantum Channel Module
Models transmission through quantum channel with loss and noise
"""

import numpy as np
import math
from dataclasses import dataclass
from typing import Tuple, Optional, List
from enum import Enum


class ChannelType(Enum):
    """Types of quantum channels"""
    FIBER = "fiber"
    FREE_SPACE = "free_space"
    LOSSLESS = "lossless"


@dataclass
class ChannelResult:
    """Result of passing through quantum channel"""
    transmitted: bool
    photon_number: int
    polarization_flipped: bool
    polarization: Tuple[int, int]
    loss_mode: str  # 'transmitted', 'lost', 'no_photon'


class QuantumChannel:
    """
    Quantum channel model with attenuation and noise.
    
    Models:
    - Channel loss (attenuation)
    - Background noise (dark counts, environmental)
    - Depolarizing noise
    """
    
    def __init__(
        self,
        distance_km: float = 0,
        loss_db_per_km: float = 0.2,
        background_noise_rate: float = 1e-6,
        depolarization_prob: float = 0.0,
        channel_type: ChannelType = ChannelType.FIBER
    ):
        """
        Initialize quantum channel.
        
        Args:
            distance_km: Channel length in kilometers
            loss_db_per_km: Loss in dB per kilometer
            background_noise_rate: Background detection rate
            depolarization_prob: Probability of depolarizing noise
            channel_type: Type of channel
        """
        self.distance_km = distance_km
        self.loss_db_per_km = loss_db_per_km
        self.background_noise_rate = background_noise_rate
        self.depolarization_prob = depolarization_prob
        self.channel_type = channel_type
        
        self._rng = np.random.default_rng()
        self._transmittance = self._calculate_transmittance()
    
    def set_seed(self, seed: int):
        """Set random seed"""
        self._rng = np.random.default_rng(seed)
    
    def _calculate_transmittance(self) -> float:
        """
        Calculate channel transmittance.
        
        T = 10^(-αL/10)
        
        where α is loss in dB/km and L is distance in km
        """
        total_loss_db = self.loss_db_per_km * self.distance_km
        return 10 ** (-total_loss_db / 10)
    
    def update_distance(self, distance_km: float):
        """Update channel distance and recalculate transmittance"""
        self.distance_km = distance_km
        self._transmittance = self._calculate_transmittance()
    
    @property
    def transmittance(self) -> float:
        """Get current channel transmittance"""
        return self._transmittance
    
    def transmit(self, pulse) -> ChannelResult:
        """
        Transmit a pulse through the channel.
        
        Args:
            pulse: Pulse object from photon source
            
        Returns:
            ChannelResult with transmission outcome
        """
        original_polarization = pulse.polarization
        photon_number = pulse.photon_number
        
        if photon_number == 0:
            return ChannelResult(
                transmitted=False,
                photon_number=0,
                polarization_flipped=False,
                polarization=original_polarization,
                loss_mode='no_photon'
            )
        
        transmitted_photons = 0
        for _ in range(photon_number):
            if self._rng.random() < self._transmittance:
                transmitted_photons += 1
        
        if transmitted_photons == 0:
            return ChannelResult(
                transmitted=False,
                photon_number=0,
                polarization_flipped=False,
                polarization=original_polarization,
                loss_mode='lost'
            )
        
        polarization_flipped = False
        final_polarization = original_polarization
        
        if self.depolarization_prob > 0:
            if self._rng.random() < self.depolarization_prob:
                polarization_flipped = True
                basis = original_polarization[0]
                bit = 1 - original_polarization[1]
                final_polarization = (basis, bit)
        
        return ChannelResult(
            transmitted=True,
            photon_number=transmitted_photons,
            polarization_flipped=polarization_flipped,
            polarization=final_polarization,
            loss_mode='transmitted'
        )
    
    def transmit_batch(self, pulses: list) -> list:
        """Transmit a batch of pulses"""
        return [self.transmit(pulse) for pulse in pulses]
    
    def get_gain(self, intensity: float) -> float:
        """
        Calculate expected gain (detection probability) for given intensity.
        
        Q_μ = Σ P(n|μ) * Y_n
        
        Simplified model assuming:
        - Y_0 = p_dark (dark count only)
        - Y_n = Y_0 + η * T for n >= 1
        
        Args:
            intensity: Mean photon number
            
        Returns:
            Expected gain
        """
        p_dark = self.background_noise_rate
        max_n = min(20, int(intensity * 5))
        
        n = np.arange(max_n + 1)
        poisson = (intensity ** n) * np.exp(-intensity) / np.array([math.factorial(i) for i in n])
        
        yields = np.array([p_dark for _ in range(max_n + 1)])
        yields[1:] = p_dark + self._transmittance
        
        return np.sum(poisson * yields)
    
    @staticmethod
    def _factorial(n: int) -> float:
        """Calculate factorial"""
        if n <= 1:
            return 1
        return math.factorial(n)


class FiberChannel(QuantumChannel):
    """Fiber optic quantum channel"""
    
    def __init__(self, distance_km: float, loss_db_per_km: float = 0.2):
        super().__init__(
            distance_km=distance_km,
            loss_db_per_km=loss_db_per_km,
            channel_type=ChannelType.FIBER
        )


class FreeSpaceChannel(QuantumChannel):
    """Free space quantum channel"""
    
    def __init__(self, distance_km: float):
        super().__init__(
            distance_km=distance_km,
            loss_db_per_km=0.1,
            channel_type=ChannelType.FREE_SPACE
        )
