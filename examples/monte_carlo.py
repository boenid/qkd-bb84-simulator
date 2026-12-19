"""
Monte Carlo Simulation
Statistical analysis using multiple simulation runs
"""

import sys
import os
import numpy as np
from typing import Dict, List

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.protocols.classic_bb84 import ClassicBB84
from src.protocols.decoy_bb84 import DecoyBB84
from src.security.gain_analysis import GainAnalysis
from src.security.secret_key_rate import SecretKeyRate


class MonteCarloSimulation:
    """
    Monte Carlo simulation for QKD protocols.
    
    Runs multiple simulations with different random seeds to obtain
    statistical distributions of key parameters.
    """
    
    def __init__(
        self,
        n_pulses: int = 50000,
        signal_intensity: float = 0.5,
        decoy_intensity: float = 0.1,
        distance_km: float = 50,
        loss_db_per_km: float = 0.2,
        detector_efficiency: float = 0.1,
        dark_count_rate: float = 1e-5,
        detector_error_rate: float = 0.015,
        n_runs: int = 100
    ):
        """
        Initialize Monte Carlo simulation.
        
        Args:
            n_pulses: Number of pulses per run
            signal_intensity: Signal intensity (μ)
            decoy_intensity: Decoy intensity (ν)
            distance_km: Channel distance
            loss_db_per_km: Channel loss
            detector_efficiency: Detector efficiency
            dark_count_rate: Dark count rate
            detector_error_rate: Detector error rate
            n_runs: Number of Monte Carlo runs
        """
        self.n_pulses = n_pulses
        self.signal_intensity = signal_intensity
        self.decoy_intensity = decoy_intensity
        self.distance_km = distance_km
        self.loss_db_per_km = loss_db_per_km
        self.detector_efficiency = detector_efficiency
        self.dark_count_rate = dark_count_rate
        self.detector_error_rate = detector_error_rate
        self.n_runs = n_runs
    
    def run_classic_bb84(self) -> Dict:
        """
        Run Monte Carlo for Classic BB84.
        
        Returns:
            Dictionary with statistical results
        """
        gains = []
        qbers = []
        sifted_lengths = []
        
        print(f"Running Classic BB84 Monte Carlo ({self.n_runs} runs)...")
        
        for i in range(self.n_runs):
            protocol = ClassicBB84(
                n_pulses=self.n_pulses,
                signal_intensity=self.signal_intensity,
                distance_km=self.distance_km,
                loss_db_per_km=self.loss_db_per_km,
                detector_efficiency=self.detector_efficiency,
                dark_count_rate=self.dark_count_rate,
                detector_error_rate=self.detector_error_rate,
                seed=i
            )
            
            result = protocol.run()
            
            gains.append(result.gain)
            qbers.append(result.qber)
            sifted_lengths.append(result.sifted_key_length)
            
            if (i + 1) % 20 == 0:
                print(f"  Completed {i + 1}/{self.n_runs}")
        
        return self._compute_statistics({
            'gain': gains,
            'qber': qbers,
            'sifted_key_length': sifted_lengths
        })
    
    def run_decoy_bb84(self) -> Dict:
        """
        Run Monte Carlo for Decoy BB84.
        
        Returns:
            Dictionary with statistical results
        """
        gains = []
        qbers = []
        sifted_lengths = []
        signal_gains = []
        decoy_gains = []
        pns_evidences = []
        
        print(f"Running Decoy BB84 Monte Carlo ({self.n_runs} runs)...")
        
        for i in range(self.n_runs):
            protocol = DecoyBB84(
                n_pulses=self.n_pulses,
                signal_intensity=self.signal_intensity,
                decoy_intensity=self.decoy_intensity,
                distance_km=self.distance_km,
                loss_db_per_km=self.loss_db_per_km,
                detector_efficiency=self.detector_efficiency,
                dark_count_rate=self.dark_count_rate,
                detector_error_rate=self.detector_error_rate,
                seed=i
            )
            
            result = protocol.run()
            
            gains.append(result.gain)
            qbers.append(result.qber)
            sifted_lengths.append(result.sifted_key_length)
            signal_gains.append(result.signal_gain)
            decoy_gains.append(result.decoy_gain)
            pns_evidences.append(result.pns_evidence)
            
            if (i + 1) % 20 == 0:
                print(f"  Completed {i + 1}/{self.n_runs}")
        
        return self._compute_statistics({
            'gain': gains,
            'qber': qbers,
            'sifted_key_length': sifted_lengths,
            'signal_gain': signal_gains,
            'decoy_gain': decoy_gains,
            'pns_evidence': pns_evidences
        })
    
    def run_comparison(self) -> Dict:
        """
        Run Monte Carlo comparison of both protocols.
        
        Returns:
            Dictionary with comparison results
        """
        classic_results = self.run_classic_bb84()
        decoy_results = self.run_decoy_bb84()
        
        return {
            'classic': classic_results,
            'decoy': decoy_results,
            'parameters': {
                'n_pulses': self.n_pulses,
                'signal_intensity': self.signal_intensity,
                'decoy_intensity': self.decoy_intensity,
                'distance_km': self.distance_km,
                'n_runs': self.n_runs
            }
        }
    
    def _compute_statistics(self, data: Dict) -> Dict:
        """
        Compute statistical measures.
        
        Args:
            data: Dictionary of lists
            
        Returns:
            Dictionary with mean, std, min, max, ci_95
        """
        stats = {}
        
        for key, values in data.items():
            arr = np.array(values)
            
            stats[key] = {
                'mean': np.mean(arr),
                'std': np.std(arr),
                'min': np.min(arr),
                'max': np.max(arr),
                'median': np.median(arr),
                'ci_95': 1.96 * np.std(arr) / np.sqrt(len(arr)),
                'raw': values
            }
        
        return stats
    
    def run_at_distances(self, distances: List[float], protocol: str = 'both') -> Dict:
        """
        Run Monte Carlo at multiple distances.
        
        Args:
            distances: List of distances in km
            protocol: 'classic', 'decoy', or 'both'
            
        Returns:
            Dictionary with results at each distance
        """
        results = {}
        
        for dist in distances:
            print(f"\n=== Distance: {dist} km ===")
            
            old_distance = self.distance_km
            self.distance_km = dist
            
            if protocol in ('classic', 'both'):
                classic = self.run_classic_bb84()
                results[f'classic_{dist}'] = classic
            
            if protocol in ('decoy', 'both'):
                decoy = self.run_decoy_bb84()
                results[f'decoy_{dist}'] = decoy
            
            self.distance_km = old_distance
        
        return results


def main():
    print("=" * 60)
    print("Monte Carlo Simulation - BB84 QKD")
    print("=" * 60)
    
    mc = MonteCarloSimulation(
        n_pulses=10000,
        signal_intensity=0.5,
        decoy_intensity=0.1,
        distance_km=50,
        n_runs=50
    )
    
    results = mc.run_comparison()
    
    print("\n" + "=" * 60)
    print("RESULTS SUMMARY")
    print("=" * 60)
    
    print("\n[Classic BB84]")
    print(f"  Gain: {results['classic']['gain']['mean']:.6f} ± {results['classic']['gain']['ci_95']:.6f}")
    print(f"  QBER: {results['classic']['qber']['mean']:.4f} ± {results['classic']['qber']['ci_95']:.4f}")
    print(f"  Sifted Key: {results['classic']['sifted_key_length']['mean']:.0f} ± {results['classic']['sifted_key_length']['ci_95']:.0f}")
    
    print("\n[Decoy BB84]")
    print(f"  Gain: {results['decoy']['gain']['mean']:.6f} ± {results['decoy']['gain']['ci_95']:.6f}")
    print(f"  QBER: {results['decoy']['qber']['mean']:.4f} ± {results['decoy']['qber']['ci_95']:.4f}")
    print(f"  Signal Gain: {results['decoy']['signal_gain']['mean']:.6f} ± {results['decoy']['signal_gain']['ci_95']:.6f}")
    print(f"  Decoy Gain: {results['decoy']['decoy_gain']['mean']:.6f} ± {results['decoy']['decoy_gain']['ci_95']:.6f}")
    print(f"  PNS Evidence: {results['decoy']['pns_evidence']['mean']:.4f} ± {results['decoy']['pns_evidence']['ci_95']:.4f}")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
