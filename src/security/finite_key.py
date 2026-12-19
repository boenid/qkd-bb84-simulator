"""
Finite Key Analysis Module
Statistical bounds for finite key lengths (Chernoff bounds)
"""

import numpy as np
from dataclasses import dataclass
from typing import Tuple, Optional


@dataclass
class FiniteKeyResult:
    """Results from finite key analysis"""
    q1_lower_bound: float = 0.0
    q1_upper_bound: float = 0.0
    e1_upper_bound: float = 0.0
    
    security_parameter: float = 1e-10
    failure_probability: float = 0.0


class ChernoffBounds:
    """
    Chernoff bound calculations for finite-key security analysis.
    
    For a set of N independent Bernoulli trials with success probability p,
    let X be the total number of successes.
    
    Upper bound: P(X > (1+δ)np) <= exp(-δ²np/3)
    Lower bound: P(X < (1-δ)np) <= exp(-δ²np/3)
    """
    
    @staticmethod
    def compute_beta(n: int, epsilon: float) -> float:
        """
        Compute β parameter for Chernoff bound.
        
        β = (1/n) × ln(1/ε)
        
        Args:
            n: Number of trials
            epsilon: Failure probability
            
        Returns:
            Beta parameter
        """
        if n <= 0 or epsilon <= 0:
            return float('inf')
        return np.log(1 / epsilon) / n
    
    @staticmethod
    def observed_to_expected_upper(
        observed: float, 
        n: int, 
        epsilon: float
    ) -> float:
        """
        Upper bound on expected value given observed value.
        
        x̄ <= x + β + √(2βx + β²)
        
        Args:
            observed: Observed value x
            n: Number of trials
            epsilon: Failure probability
            
        Returns:
            Upper bound on expected value
        """
        beta = ChernoffBounds.compute_beta(n, epsilon)
        
        term1 = beta
        term2 = np.sqrt(2 * beta * observed + beta ** 2)
        
        return observed + term1 + term2
    
    @staticmethod
    def observed_to_expected_lower(
        observed: float, 
        n: int, 
        epsilon: float
    ) -> float:
        """
        Lower bound on expected value given observed value.
        
        x̄ >= x - β - √(2βx + β²)
        
        Args:
            observed: Observed value x
            n: Number of trials
            epsilon: Failure probability
            
        Returns:
            Lower bound on expected value
        """
        beta = ChernoffBounds.compute_beta(n, epsilon)
        
        term = beta + np.sqrt(2 * beta * observed + beta ** 2)
        
        return max(0, observed - term)
    
    @staticmethod
    def expected_to_observed_upper(
        expected: float, 
        n: int, 
        epsilon: float
    ) -> float:
        """
        Upper bound on observed value given expected value.
        
        x <= x* + β/2 + √(2βx* + β²/4)
        
        Args:
            expected: Expected value x*
            n: Number of trials
            epsilon: Failure probability
            
        Returns:
            Upper bound on observed value
        """
        beta = ChernoffBounds.compute_beta(n, epsilon)
        
        term1 = beta / 2
        term2 = np.sqrt(2 * beta * expected + beta ** 2 / 4)
        
        return expected + term1 + term2
    
    @staticmethod
    def expected_to_observed_lower(
        expected: float, 
        n: int, 
        epsilon: float
    ) -> float:
        """
        Lower bound on observed value given expected value.
        
        x >= x* - √(2βx*)
        
        Args:
            expected: Expected value x*
            n: Number of trials
            epsilon: Failure probability
            
        Returns:
            Lower bound on observed value
        """
        beta = ChernoffBounds.compute_beta(n, epsilon)
        
        term = np.sqrt(2 * beta * expected)
        
        return max(0, expected - term)


class FiniteKeyAnalysis:
    """
    Finite key analysis for decoy-state BB84.
    
    Applies Chernoff bounds to:
    - Single-photon gain Q_1
    - Single-photon error rate e_1
    """
    
    def __init__(
        self,
        n_pulses: int = 1e8,
        security_parameter: float = 1e-10,
        error_reconciliation_efficiency: float = 1.16
    ):
        """
        Initialize finite key analysis.
        
        Args:
            n_pulses: Total number of pulses
            security_parameter: Security parameter (ε)
            error_reconciliation_efficiency: Error reconciliation efficiency (f)
        """
        self.n = int(n_pulses)
        self.epsilon = security_parameter
        self.f = error_reconciliation_efficiency
    
    def bound_single_photon_gain(
        self,
        observed_gain: float,
        intensity: float,
        n_detections: int
    ) -> Tuple[float, float]:
        """
        Bound single-photon gain with finite-key effects.
        
        Args:
            observed_gain: Observed gain
            intensity: Mean photon number
            n_detections: Number of detection events
            
        Returns:
            Tuple of (lower_bound, upper_bound)
        """
        if n_detections <= 0:
            return 0.0, 1.0
        
        epsilon_1 = self.epsilon / 3
        
        expected = observed_gain * self.n
        
        upper = ChernoffBounds.expected_to_observed_upper(expected, n_detections, epsilon_1)
        lower = ChernoffBounds.expected_to_observed_lower(expected, n_detections, epsilon_1)
        
        p1 = intensity * np.exp(-intensity)
        
        q1_upper = upper * p1 / n_detections if n_detections > 0 else 1
        q1_lower = lower * p1 / n_detections if n_detections > 0 else 0
        
        return max(0, q1_lower), min(1, q1_upper)
    
    def bound_error_rate(
        self,
        observed_error_rate: float,
        n_bits: int
    ) -> float:
        """
        Upper bound on error rate with finite-key effects.
        
        Args:
            observed_error_rate: Observed QBER
            n_bits: Number of bits in sifted key
            
        Returns:
            Upper bound on error rate
        """
        if n_bits <= 0:
            return 0.5
        
        epsilon_e = self.epsilon / 3
        
        upper = ChernoffBounds.observed_to_expected_upper(
            observed_error_rate, n_bits, epsilon_e
        )
        
        return min(0.5, upper)
    
    def analyze(
        self,
        signal_gain: float,
        signal_qber: float,
        decoy_gain: float,
        decoy_qber: float,
        signal_intensity: float,
        decoy_intensity: float,
        n_signal_detections: int,
        n_decoy_detections: int,
        n_sifted_bits: int
    ) -> FiniteKeyResult:
        """
        Perform complete finite key analysis.
        
        Args:
            signal_gain: Observed signal gain
            signal_qber: Observed signal QBER
            decoy_gain: Observed decoy gain
            decoy_qber: Observed decoy QBER
            signal_intensity: Signal intensity μ
            decoy_intensity: Decoy intensity ν
            n_signal_detections: Number of signal detections
            n_decoy_detections: Number of decoy detections
            n_sifted_bits: Number of sifted key bits
            
        Returns:
            FiniteKeyResult
        """
        from .gain_analysis import GainAnalysis
        
        gain_analysis = GainAnalysis(
            signal_intensity=signal_intensity,
            decoy_intensity=decoy_intensity
        )
        
        q1_estimate = gain_analysis.estimate_single_photon_gain(
            signal_gain, decoy_gain
        )
        
        q1_lower, q1_upper = self.bound_single_photon_gain(
            q1_estimate, signal_intensity, n_signal_detections
        )
        
        e1_upper = self.bound_error_rate(signal_qber, n_sifted_bits)
        
        return FiniteKeyResult(
            q1_lower_bound=q1_lower,
            q1_upper_bound=q1_upper,
            e1_upper_bound=e1_upper,
            security_parameter=self.epsilon,
            failure_probability=self.epsilon
        )
    
    def update_n_pulses(self, n_pulses: int):
        """Update number of pulses"""
        self.n = int(n_pulses)
