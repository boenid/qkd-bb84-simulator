"""
Gain Analysis Module
Calculate gains (detection probabilities) for different intensity states
"""

import numpy as np
import math
from dataclasses import dataclass
from typing import Tuple, Optional


@dataclass
class GainResult:
    """Results from gain analysis"""
    signal_gain: float = 0.0
    decoy_gain: float = 0.0
    vacuum_gain: float = 0.0
    
    signal_yield: float = 0.0
    decoy_yield: float = 0.0
    vacuum_yield: float = 0.0
    
    estimated_single_photon_gain: float = 0.0
    estimated_single_photon_yield: float = 0.0
    
    multi_photon_fraction: float = 0.0


class GainAnalysis:
    """
    Gain analysis for decoy-state protocol.
    
    Calculates:
    - Gain Q_μ, Q_ν, Q_0 (detection probabilities)
    - Yields Y_n (conditional detection probabilities)
    - Single-photon gain estimation
    """
    
    def __init__(
        self,
        signal_intensity: float = 0.5,
        decoy_intensity: float = 0.1,
        detector_efficiency: float = 0.1,
        dark_count_rate: float = 1e-5,
        channel_transmittance: float = 0.1
    ):
        """
        Initialize gain analysis.
        
        Args:
            signal_intensity: Signal mean photon number (μ)
            decoy_intensity: Decoy mean photon number (ν)
            detector_efficiency: Detector efficiency (η)
            dark_count_rate: Dark count probability
            channel_transmittance: Channel transmittance (T)
        """
        self.mu = signal_intensity
        self.nu = decoy_intensity
        self.eta = detector_efficiency
        self.p_dark = dark_count_rate
        self.T = channel_transmittance
    
    def _poisson_prob(self, n: int, intensity: float) -> float:
        """Calculate Poisson probability P(n|intensity)"""
        return (intensity ** n) * np.exp(-intensity) / math.factorial(n)
    
    def _yield_function(self, n: int) -> float:
        """
        Calculate yield Y_n.
        
        Y_n = Y_0 + ηT for n >= 1
        Y_0 = p_dark (dark count only)
        
        Args:
            n: Photon number
            
        Returns:
            Yield
        """
        if n == 0:
            return self.p_dark
        return self.p_dark + self.eta * self.T
    
    def calculate_signal_gain(self) -> float:
        """
        Calculate signal gain Q_μ.
        
        Q_μ = Σ P(n|μ) × Y_n
        
        Returns:
            Signal gain
        """
        max_n = min(20, int(self.mu * 5))
        gain = 0.0
        
        for n in range(max_n + 1):
            p_n = self._poisson_prob(n, self.mu)
            y_n = self._yield_function(n)
            gain += p_n * y_n
        
        return gain
    
    def calculate_decoy_gain(self) -> float:
        """
        Calculate decoy gain Q_ν.
        
        Returns:
            Decoy gain
        """
        max_n = min(20, int(self.nu * 5))
        gain = 0.0
        
        for n in range(max_n + 1):
            p_n = self._poisson_prob(n, self.nu)
            y_n = self._yield_function(n)
            gain += p_n * y_n
        
        return gain
    
    def calculate_vacuum_gain(self) -> float:
        """
        Calculate vacuum gain Q_0.
        
        Returns:
            Vacuum gain
        """
        return self.p_dark
    
    def calculate_all_gains(self) -> GainResult:
        """
        Calculate all gains and yields.
        
        Returns:
            GainResult
        """
        signal_gain = self.calculate_signal_gain()
        decoy_gain = self.calculate_decoy_gain()
        vacuum_gain = self.calculate_vacuum_gain()
        
        signal_yield = signal_gain / self.mu if self.mu > 0 else 0
        decoy_yield = decoy_gain / self.nu if self.nu > 0 else 0
        vacuum_yield = vacuum_gain
        
        p_multi = 1 - np.exp(-self.mu) - self.mu * np.exp(-self.mu)
        
        q1 = self.estimate_single_photon_gain(signal_gain, decoy_gain)
        
        y1 = q1 / (self.mu * np.exp(-self.mu)) if self.mu > 0 else 0
        
        return GainResult(
            signal_gain=signal_gain,
            decoy_gain=decoy_gain,
            vacuum_gain=vacuum_gain,
            signal_yield=signal_yield,
            decoy_yield=decoy_yield,
            vacuum_yield=vacuum_yield,
            estimated_single_photon_gain=q1,
            estimated_single_photon_yield=y1,
            multi_photon_fraction=p_multi
        )
    
    def estimate_single_photon_gain(
        self, 
        signal_gain: float, 
        decoy_gain: float
    ) -> float:
        """
        Estimate single-photon gain Q_1.
        
        Using decoy-state inequalities:
        Y_1 >= (μ / (μν - ν²)) × (Q_ν × e^ν - Q_μ × (ν²/μ²) × e^μ)
        
        Args:
            signal_gain: Q_μ
            decoy_gain: Q_ν
            
        Returns:
            Estimated single-photon gain
        """
        if self.mu <= self.nu:
            return 0.0
        
        mu = self.mu
        nu = self.nu
        
        term1 = decoy_gain * np.exp(nu)
        term2 = signal_gain * (nu ** 2 / mu ** 2) * np.exp(mu)
        
        y1_numerator = mu / (mu * nu - nu ** 2)
        y1_bound = y1_numerator * max(0, term1 - term2)
        
        p1 = mu * np.exp(-mu)
        q1 = p1 * y1_bound
        
        return max(0, q1)
    
    def estimate_single_photon_error(
        self,
        signal_gain: float,
        signal_qber: float,
        decoy_gain: float,
        decoy_qber: float
    ) -> float:
        """
        Estimate single-photon error rate e_1.
        
        e_1 = (Q_μ × E_μ - Q_ν × E_ν × ν²/μ² × e^(μ-ν)) / Q_1
        
        Args:
            signal_gain: Q_μ
            signal_qber: E_μ
            decoy_gain: Q_ν
            decoy_qber: E_ν
            
        Returns:
            Estimated single-photon error rate
        """
        q1 = self.estimate_single_photon_gain(signal_gain, decoy_gain)
        
        if q1 <= 0:
            return 0.5
        
        numerator = signal_gain * signal_qber
        correction = decoy_gain * decoy_qber * (self.nu ** 2 / self.mu ** 2) * np.exp(self.mu - self.nu)
        
        e1 = (numerator - correction) / q1
        
        return max(0, min(0.5, e1))
    
    def update_parameters(
        self,
        channel_transmittance: Optional[float] = None,
        detector_efficiency: Optional[float] = None,
        dark_count_rate: Optional[float] = None
    ):
        """Update physical parameters"""
        if channel_transmittance is not None:
            self.T = channel_transmittance
        if detector_efficiency is not None:
            self.eta = detector_efficiency
        if dark_count_rate is not None:
            self.p_dark = dark_count_rate
