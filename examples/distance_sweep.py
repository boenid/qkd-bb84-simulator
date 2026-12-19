"""
Distance Sweep Script
Compare protocols across 0-100km range
"""

import sys
import os
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.analysis.comparator import ProtocolComparator
from src.visualization.plots import plot_key_rate_vs_distance, plot_qber_vs_distance, plot_comparison


def main():
    print("=" * 60)
    print("BB84 Distance Sweep Simulation")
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
    
    print("\nRunning simulation for distances 0-100 km...")
    
    result = comparator.run_simulation(
        distance_range=(0, 100),
        n_points=20,
        with_pns_attack=True,
        pns_attack_strength=0.5
    )
    
    print("\n[Results Summary]")
    print(f"    Classic BB84 Max Distance: {result.classic_max_distance:.1f} km")
    print(f"    Decoy BB84 Max Distance: {result.decoy_max_distance:.1f} km")
    
    print("\n[Key Rates at Different Distances]")
    print("-" * 50)
    print(f"{'Distance (km)':<15} {'Classic':<15} {'Decoy':<15}")
    print("-" * 50)
    
    for i in range(0, len(result.distances), 4):
        d = result.distances[i]
        c = result.classic_key_rates[i]
        dec = result.decoy_key_rates[i]
        print(f"{d:<15.1f} {c:<15.8f} {dec:<15.8f}")
    
    print("\n[PNS Attack Analysis]")
    print("-" * 50)
    for i in range(len(result.distances)):
        if result.pns_detected[i]:
            print(f"    PNS Detected at {result.distances[i]:.1f} km "
                  f"(evidence: {result.pns_evidence[i]:.4f})")
    
    print("\n[Generating Plots...]")
    
    plot_comparison({
        'distances': result.distances,
        'classic_rates': result.classic_key_rates,
        'decoy_rates': result.decoy_key_rates,
        'classic_qber': result.classic_qber,
        'decoy_qber': result.decoy_qber,
        'signal_gains': result.signal_gains,
        'decoy_gains': result.decoy_gains,
        'pns_evidence': result.pns_evidence,
        'pns_threshold': 0.15,
    })
    
    print("\n" + "=" * 60)
    print("Simulation Complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
