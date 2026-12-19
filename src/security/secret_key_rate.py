"""
Secret Key Rate Module
Calculate secret key rate for BB84 protocols
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional


@dataclass
class KeyRateResult:
    """Results from secret key rate calculation"""
    secret_key_rate: float = 0.0
    asymptotic_rate: float = 0.0
    
    single_photon_rate: float = 0.0
    privacy_leakage: float = 0.0
    error_correction_leakage: float = 0.0
    
    rate_per_pulse: float = 0.0
    rate_per_sifted: float = 0.0
    
    is_viable: bool = False


def binary_entropy(p: float) -> float:
    """
    Binary entropy function.
    
    H(p) = -p log₂(p) - (1-p) log₂(1-p)
    
    Args:
        p: Probability (0 <= p <= 1)
        
    Returns:
        Entropy value
    """
    if p <= 0 or p >= 1:
        return 0.0
    return -p * np.log2(p) - (1 - p) * np.log2(1 - p)


class SecretKeyRate:
    """
    Secret key rate calculation for BB84.
    
    Formula (asymptotic):
    R >= q × [Q₁ × (1 - H(e₁)) - Q_μ × f × H(E_μ)]
    
    Where:
    - q: Protocol efficiency (0.5 for BB84)
    - Q₁: Single-photon gain
    - e₁: Single-photon error rate
    - Q_μ: Signal gain
    - E_μ: Signal QBER
    - f: Error reconciliation efficiency
    - H: Binary entropy
    """
    
    def __init__(
        self,
        protocol_efficiency: float = 0.5,
        error_reconciliation_efficiency: float = 1.16
    ):
        """
        Initialize secret key rate calculator.
        
        Args:
            protocol_efficiency: q factor (0.5 for symmetric BB84)
            error_reconciliation_efficiency: f factor (typically 1.16)
        """
        self.q = protocol_efficiency
        self.f = error_reconciliation_efficiency
    
    def calculate_asymptotic(
        self,
        signal_gain: float,
        signal_qber: float,
        single_photon_gain: float,
        single_photon_error: float
    ) -> float:
        """
        Calculate asymptotic secret key rate.
        
        Args:
            signal_gain: Q_μ
            signal_qber: E_μ
            single_photon_gain: Q_1
            single_photon_error: e_1
            
        Returns:
            Asymptotic secret key rate (bits per pulse)
        """
        if signal_gain <= 0 or single_photon_gain <= 0:
            return 0.0
        
        if signal_qber > 0.11:
            return 0.0
        
        term1 = single_photon_gain * (1 - binary_entropy(single_photon_error))
        
        term2 = signal_gain * self.f * binary_entropy(signal_qber)
        
        rate = self.q * (term1 - term2)
        
        return max(0, rate)
    
    def calculate_finite_key(
        self,
        signal_gain: float,
        signal_qber: float,
        single_photon_gain_lower: float,
        single_photon_error_upper: float,
        n_pulses: int,
        security_parameter: float = 1e-10
    ) -> float:
        """
        Calculate finite-key secret key rate.
        
        R >= q × [Q₁ × (1 - H(e₁)) - Q_μ × f × H(E_μ)] / N
            - (1/N) × log(1/ε)
        
        Args:
            signal_gain: Q_μ
            signal_qber: E_μ
            single_photon_gain_lower: Lower bound on Q_1
            single_photon_error_upper: Upper bound on e_1
            n_pulses: Number of pulses N
            security_parameter: Security parameter ε
            
        Returns:
            Finite-key secret key rate
        """
        if n_pulses <= 0:
            return 0.0
        
        asymptotic = self.calculate_asymptotic(
            signal_gain,
            signal_qber,
            single_photon_gain_lower,
            single_photon_error_upper
        )
        
        correction = np.log(1 / security_parameter) / n_pulses
        
        rate = asymptotic - correction
        
        return max(0, rate)
    
    def calculate(
        self,
        signal_gain: float,
        signal_qber: float,
        single_photon_gain: float,
        single_photon_error: float,
        n_pulses: Optional[int] = None,
        finite_key: bool = False,
        security_parameter: float = 1e-10
    ) -> KeyRateResult:
        """
        Calculate secret key rate.
        
        Args:
            signal_gain: Q_μ
            signal_qber: E_μ
            single_photon_gain: Q_1
            single_photon_error: e_1
            n_pulses: Number of pulses (for finite-key)
            finite_key: Whether to apply finite-key corrections
            security_parameter: Security parameter ε
            
        Returns:
            KeyRateResult
        """
        if finite_key and n_pulses is not None:
            rate = self.calculate_finite_key(
                signal_gain,
                signal_qber,
                single_photon_gain,
                single_photon_error,
                n_pulses,
                security_parameter
            )
            rate_per_pulse = rate
            rate_per_sifted = rate * n_pulses / max(signal_gain * n_pulses, 1)
        else:
            rate = self.calculate_asymptotic(
                signal_gain,
                signal_qber,
                single_photon_gain,
                single_photon_error
            )
            rate_per_pulse = rate
            rate_per_sifted = rate / max(signal_gain, 1e-15) if signal_gain > 0 else 0
        
        privacy = single_photon_gain * binary_entropy(single_photon_error) if single_photon_gain > 0 else 0
        error_corr = signal_gain * self.f * binary_entropy(signal_qber) if signal_gain > 0 else 0
        
        return KeyRateResult(
            secret_key_rate=rate,
            asymptotic_rate=rate,
            single_photon_rate=single_photon_gain,
            privacy_leakage=privacy,
            error_correction_leakage=error_corr,
            rate_per_pulse=rate_per_pulse,
            rate_per_sifted=rate_per_sifted,
            is_viable=rate > 0
        )
    
    def find_max_distance(
        self,
        get_params_at_distance,
        min_rate: float = 1e-10,
        max_distance: float = 200,
        step: float = 5
    ) -> float:
        """
        Find maximum distance for positive key rate.
        
        Args:
            get_params_at_distance: Function that returns (gain, qber, q1, e1) at distance
            min_rate: Minimum acceptable key rate
            max_distance: Maximum distance to check
            step: Distance step size
            
        Returns:
            Maximum distance in km
        """
        for distance in np.arange(0, max_distance + step, step):
            gain, qber, q1, e1 = get_params_at_distance(distance)
            
            rate = self.calculate_asymptotic(gain, qber, q1, e1)
            
            if rate < min_rate:
                return distance - step
        
        return max_distance
    
    def optimize_intensities(
        self,
        channel_transmittance: float,
        detector_efficiency: float,
        dark_count_rate: float,
        distance_km: float,
        search_range: tuple = (0.1, 1.0)
    ) -> tuple:
        """
        Optimize signal and decoy intensities for maximum key rate.
        
        Args:
            channel_transmittance: Channel transmittance
            detector_efficiency: Detector efficiency
            dark_count_rate: Dark count rate
            distance_km: Distance in km
            search_range: Search range for intensities
            
        Returns:
            Tuple of (optimal_mu, optimal_nu, max_rate)
        """
        from .gain_analysis import GainAnalysis
        
        best_rate = 0
        best_mu = 0.5
        best_nu = 0.1
        
        for mu in np.linspace(search_range[0], search_range[1], 20):
            for nu in np.linspace(0.01, min(mu - 0.05, 0.3), 15):
                if nu >= mu:
                    continue
                
                gain_analysis = GainAnalysis(
                    signal_intensity=mu,
                    decoy_intensity=nu,
                    detector_efficiency=detector_efficiency,
                    dark_count_rate=dark_count_rate,
                    channel_transmittance=channel_transmittance
                )
                
                result = gain_analysis.calculate_all_gains()
                
                rate = self.calculate_asymptotic(
                    signal_gain=result.signal_gain,
                    signal_qber=0.01,
                    single_photon_gain=result.estimated_single_photon_gain,
                    single_photon_error=0.01
                )
                
                if rate > best_rate:
                    best_rate = rate
                    best_mu = mu
                    best_nu = nu
        
        return best_mu, best_nu, best_rate
