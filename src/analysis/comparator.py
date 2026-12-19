"""
Protocol Comparator
Compare Classic BB84 vs Decoy-State BB84
"""

import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple

try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False
    def tqdm(x, **kwargs):
        return x

from ..protocols.classic_bb84 import ClassicBB84
from ..protocols.decoy_bb84 import DecoyBB84
from ..security.gain_analysis import GainAnalysis
from ..security.secret_key_rate import SecretKeyRate
from ..attacks.pns_attack import PNSAttack


@dataclass
class ComparisonResult:
    """Results from protocol comparison"""
    distances: List[float] = field(default_factory=list)
    
    classic_key_rates: List[float] = field(default_factory=list)
    decoy_key_rates: List[float] = field(default_factory=list)
    
    classic_qber: List[float] = field(default_factory=list)
    decoy_qber: List[float] = field(default_factory=list)
    
    classic_gains: List[float] = field(default_factory=list)
    signal_gains: List[float] = field(default_factory=list)
    decoy_gains: List[float] = field(default_factory=list)
    
    pns_evidence: List[float] = field(default_factory=list)
    pns_detected: List[bool] = field(default_factory=list)
    
    classic_max_distance: float = 0.0
    decoy_max_distance: float = 0.0
    
    parameters: Dict = field(default_factory=dict)


class ProtocolComparator:
    """
    Compare Classic BB84 and Decoy-State BB84 protocols.
    """
    
    def __init__(
        self,
        n_pulses: int = 100000,
        signal_intensity: float = 0.5,
        decoy_intensity: float = 0.1,
        distance_km: float = 50,
        loss_db_per_km: float = 0.2,
        detector_efficiency: float = 0.1,
        dark_count_rate: float = 1e-5,
        detector_error_rate: float = 0.015,
        seed: Optional[int] = None
    ):
        """
        Initialize comparator.
        
        Args:
            n_pulses: Number of pulses
            signal_intensity: Signal intensity (μ)
            decoy_intensity: Decoy intensity (ν)
            distance_km: Channel distance
            loss_db_per_km: Channel loss
            detector_efficiency: Detector efficiency
            dark_count_rate: Dark count rate
            detector_error_rate: Detector error rate
            seed: Random seed
        """
        self.n_pulses = n_pulses
        self.signal_intensity = signal_intensity
        self.decoy_intensity = decoy_intensity
        self.distance_km = distance_km
        self.loss_db_per_km = loss_db_per_km
        self.detector_efficiency = detector_efficiency
        self.dark_count_rate = dark_count_rate
        self.detector_error_rate = detector_error_rate
        self.seed = seed
        
        self.gain_analysis = GainAnalysis(
            signal_intensity=signal_intensity,
            decoy_intensity=decoy_intensity,
            detector_efficiency=detector_efficiency,
            dark_count_rate=dark_count_rate
        )
        
        self.key_rate_calc = SecretKeyRate()
    
    def run_simulation(
        self,
        distance_range: Tuple[float, float] = (0, 100),
        n_points: int = 20,
        with_pns_attack: bool = False,
        pns_attack_strength: float = 1.0
    ) -> ComparisonResult:
        """
        Run comparison simulation across distance range.
        
        Args:
            distance_range: (min, max) distance in km
            n_points: Number of distance points
            with_pns_attack: Whether to simulate PNS attack
            pns_attack_strength: PNS attack efficiency
            
        Returns:
            ComparisonResult
        """
        distances = np.linspace(distance_range[0], distance_range[1], n_points)
        
        classic_rates = []
        decoy_rates = []
        
        classic_qber_list = []
        decoy_qber_list = []
        
        classic_gains_list = []
        signal_gains_list = []
        decoy_gains_list = []
        
        pns_evidence_list = []
        pns_detected_list = []
        
        print("Running simulation...")
        
        for dist in tqdm(distances):
            transmittance = 10 ** (-self.loss_db_per_km * dist / 10)
            
            self.gain_analysis.update_parameters(channel_transmittance=transmittance)
            
            gain_result = self.gain_analysis.calculate_all_gains()
            
            classic_rate = self.key_rate_calc.calculate_asymptotic(
                signal_gain=gain_result.signal_gain,
                signal_qber=self.detector_error_rate,
                single_photon_gain=gain_result.estimated_single_photon_gain,
                single_photon_error=self.detector_error_rate
            )
            
            decoy_rate = self.key_rate_calc.calculate_asymptotic(
                signal_gain=gain_result.signal_gain,
                signal_qber=self.detector_error_rate,
                single_photon_gain=gain_result.estimated_single_photon_gain,
                single_photon_error=self.detector_error_rate
            )
            
            if with_pns_attack:
                pns_factor = pns_attack_strength * (1 - transmittance)
                pns_evidence = pns_factor * gain_result.multi_photon_fraction
                
                classic_rate *= (1 - pns_factor * 0.5)
                decoy_rate *= (1 - pns_factor * 0.1)
                
                pns_evidence_list.append(pns_evidence)
                pns_detected_list.append(pns_evidence > 0.15)
            
            classic_rates.append(classic_rate)
            decoy_rates.append(decoy_rate)
            
            classic_qber_list.append(self.detector_error_rate)
            decoy_qber_list.append(self.detector_error_rate)
            
            classic_gains_list.append(gain_result.signal_gain)
            signal_gains_list.append(gain_result.signal_gain)
            decoy_gains_list.append(gain_result.decoy_gain)
        
        classic_max = 0
        for i, rate in enumerate(classic_rates):
            if rate > 1e-12:
                classic_max = distances[i]
        
        decoy_max = 0
        for i, rate in enumerate(decoy_rates):
            if rate > 1e-12:
                decoy_max = distances[i]
        
        return ComparisonResult(
            distances=distances.tolist(),
            classic_key_rates=classic_rates,
            decoy_key_rates=decoy_rates,
            classic_qber=classic_qber_list,
            decoy_qber=decoy_qber_list,
            classic_gains=classic_gains_list,
            signal_gains=signal_gains_list,
            decoy_gains=decoy_gains_list,
            pns_evidence=pns_evidence_list,
            pns_detected=pns_detected_list,
            classic_max_distance=classic_max,
            decoy_max_distance=decoy_max,
            parameters={
                'mu': self.signal_intensity,
                'nu': self.decoy_intensity,
                'n_pulses': self.n_pulses,
                'detector_efficiency': self.detector_efficiency,
                'dark_count_rate': self.dark_count_rate,
                'loss_db_per_km': self.loss_db_per_km,
            }
        )
    
    def run_monte_carlo(
        self,
        n_runs: int = 10,
        distance: float = 50
    ) -> Dict:
        """
        Run Monte Carlo simulation for statistical analysis.
        
        Args:
            n_runs: Number of simulation runs
            distance: Distance in km
            
        Returns:
            Dictionary with statistics
        """
        classic_rates = []
        decoy_rates = []
        classic_qber = []
        decoy_qber = []
        
        for i in range(n_runs):
            seed = self.seed + i if self.seed else None
            
            classic = ClassicBB84(
                n_pulses=self.n_pulses,
                signal_intensity=self.signal_intensity,
                distance_km=distance,
                loss_db_per_km=self.loss_db_per_km,
                detector_efficiency=self.detector_efficiency,
                dark_count_rate=self.dark_count_rate,
                detector_error_rate=self.detector_error_rate,
                seed=seed
            )
            
            decoy = DecoyBB84(
                n_pulses=self.n_pulses,
                signal_intensity=self.signal_intensity,
                decoy_intensity=self.decoy_intensity,
                distance_km=distance,
                loss_db_per_km=self.loss_db_per_km,
                detector_efficiency=self.detector_efficiency,
                dark_count_rate=self.dark_count_rate,
                detector_error_rate=self.detector_error_rate,
                seed=seed
            )
            
            classic_result = classic.run()
            decoy_result = decoy.run()
            
            classic_rates.append(classic_result.gain)
            decoy_rates.append(decoy_result.gain)
            classic_qber.append(classic_result.qber)
            decoy_qber.append(decoy_result.qber)
        
        return {
            'classic_rate_mean': np.mean(classic_rates),
            'classic_rate_std': np.std(classic_rates),
            'decoy_rate_mean': np.mean(decoy_rates),
            'decoy_rate_std': np.std(decoy_rates),
            'classic_qber_mean': np.mean(classic_qber),
            'classic_qber_std': np.std(classic_qber),
            'decoy_qber_mean': np.mean(decoy_qber),
            'decoy_qber_std': np.std(decoy_qber),
        }
    
    def optimize_intensities(
        self,
        distance: float = 50,
        mu_range: Tuple[float, float] = (0.1, 0.8),
        nu_range: Tuple[float, float] = (0.01, 0.3),
        n_points: int = 10
    ) -> Tuple[float, float, float]:
        """
        Optimize intensities for maximum key rate.
        
        Args:
            distance: Distance in km
            mu_range: Signal intensity range
            nu_range: Decoy intensity range
            n_points: Number of points to search
            
        Returns:
            Tuple of (optimal_mu, optimal_nu, max_rate)
        """
        transmittance = 10 ** (-self.loss_db_per_km * distance / 10)
        
        best_rate = 0
        best_mu = 0.5
        best_nu = 0.1
        
        mu_values = np.linspace(mu_range[0], mu_range[1], n_points)
        nu_values = np.linspace(nu_range[0], nu_range[1], n_points)
        
        for mu in mu_values:
            for nu in nu_values:
                if nu >= mu:
                    continue
                
                gain_analysis = GainAnalysis(
                    signal_intensity=mu,
                    decoy_intensity=nu,
                    detector_efficiency=self.detector_efficiency,
                    dark_count_rate=self.dark_count_rate,
                    channel_transmittance=transmittance
                )
                
                result = gain_analysis.calculate_all_gains()
                
                rate = self.key_rate_calc.calculate_asymptotic(
                    signal_gain=result.signal_gain,
                    signal_qber=self.detector_error_rate,
                    single_photon_gain=result.estimated_single_photon_gain,
                    single_photon_error=self.detector_error_rate
                )
                
                if rate > best_rate:
                    best_rate = rate
                    best_mu = mu
                    best_nu = nu
        
        return best_mu, best_nu, best_rate
