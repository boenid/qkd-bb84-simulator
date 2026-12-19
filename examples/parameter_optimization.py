"""
Parameter Optimization Script
Find optimal intensities for maximum key rate
"""

import sys
import os
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.analysis.comparator import ProtocolComparator
from src.visualization.plots import plot_intensity_optimization


def main():
    print("=" * 60)
    print("Intensity Optimization")
    print("=" * 60)
    
    comparator = ProtocolComparator(
        n_pulses=100000,
        signal_intensity=0.5,
        decoy_intensity=0.1,
        distance_km=50,
        loss_db_per_km=0.2,
        detector_efficiency=0.1,
        dark_count_rate=1e-5,
        detector_error_rate=0.015,
        seed=42
    )
    
    distances = [20, 50, 80, 100]
    
    for dist in distances:
        print(f"\n[Optimizing for distance: {dist} km]")
        
        opt_mu, opt_nu, max_rate = comparator.optimize_intensities(
            distance=dist,
            mu_range=(0.1, 0.8),
            nu_range=(0.01, 0.3),
            n_points=15
        )
        
        print(f"    Optimal μ: {opt_mu:.4f}")
        print(f"    Optimal ν: {opt_nu:.4f}")
        print(f"    Max Key Rate: {max_rate:.8f} bits/pulse")
    
    print("\n[Generating Intensity Optimization Heatmap for 50km...]")
    
    mu_values = np.linspace(0.1, 0.8, 20)
    nu_values = np.linspace(0.01, 0.3, 20)
    
    transmittance = 10 ** (-0.2 * 50 / 10)
    
    from src.security.gain_analysis import GainAnalysis
    from src.security.secret_key_rate import SecretKeyRate
    
    key_rate = SecretKeyRate()
    
    rates = np.zeros((len(nu_values), len(mu_values)))
    
    for i, nu in enumerate(nu_values):
        for j, mu in enumerate(mu_values):
            if nu >= mu:
                rates[i, j] = 0
                continue
            
            gain_analysis = GainAnalysis(
                signal_intensity=mu,
                decoy_intensity=nu,
                detector_efficiency=0.1,
                dark_count_rate=1e-5,
                channel_transmittance=transmittance
            )
            
            result = gain_analysis.calculate_all_gains()
            
            rate = key_rate.calculate_asymptotic(
                signal_gain=result.signal_gain,
                signal_qber=0.015,
                single_photon_gain=result.estimated_single_photon_gain,
                single_photon_error=0.015
            )
            
            rates[i, j] = rate
    
    plot_intensity_optimization(
        mu_values=mu_values,
        nu_values=nu_values,
        rates=rates,
        title="Key Rate vs Intensities (50 km)"
    )
    
    print("\n" + "=" * 60)
    print("Optimization Complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
