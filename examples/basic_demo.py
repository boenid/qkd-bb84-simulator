"""
Basic Demo Script
Run a simple BB84 simulation
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.protocols.classic_bb84 import ClassicBB84
from src.protocols.decoy_bb84 import DecoyBB84
from src.security.gain_analysis import GainAnalysis
from src.security.secret_key_rate import SecretKeyRate


def main():
    print("=" * 60)
    print("BB84 QKD Simulator - Basic Demo")
    print("=" * 60)
    
    params = {
        'n_pulses': 100000,
        'signal_intensity': 0.5,
        'decoy_intensity': 0.1,
        'distance_km': 50,
        'loss_db_per_km': 0.2,
        'detector_efficiency': 0.1,
        'dark_count_rate': 1e-5,
        'detector_error_rate': 0.015,
        'seed': 42
    }
    
    print("\n[1] Running Classic BB84...")
    classic = ClassicBB84(**params)
    classic_result = classic.run()
    
    print(f"    Raw Key Length: {classic_result.raw_key_length}")
    print(f"    Sifted Key Length: {classic_result.sifted_key_length}")
    print(f"    QBER: {classic_result.qber:.4f}")
    print(f"    Gain: {classic_result.gain:.6f}")
    
    print("\n[2] Running Decoy-State BB84...")
    decoy = DecoyBB84(**params)
    decoy_result = decoy.run()
    
    print(f"    Raw Key Length: {decoy_result.raw_key_length}")
    print(f"    Sifted Key Length: {decoy_result.sifted_key_length}")
    print(f"    QBER: {decoy_result.qber:.4f}")
    print(f"    Gain: {decoy_result.gain:.6f}")
    print(f"    Signal Gain: {decoy_result.signal_gain:.6f}")
    print(f"    Decoy Gain: {decoy_result.decoy_gain:.6f}")
    print(f"    PNS Detected: {decoy_result.pns_detected}")
    print(f"    PNS Evidence: {decoy_result.pns_evidence:.4f}")
    
    print("\n[3] Theoretical Analysis...")
    
    transmittance = 10 ** (-params['loss_db_per_km'] * params['distance_km'] / 10)
    
    gain_analysis = GainAnalysis(
        signal_intensity=params['signal_intensity'],
        decoy_intensity=params['decoy_intensity'],
        detector_efficiency=params['detector_efficiency'],
        dark_count_rate=params['dark_count_rate'],
        channel_transmittance=transmittance
    )
    
    gain_result = gain_analysis.calculate_all_gains()
    
    print(f"    Signal Gain (Q_μ): {gain_result.signal_gain:.6f}")
    print(f"    Decoy Gain (Q_ν): {gain_result.decoy_gain:.6f}")
    print(f"    Single-Photon Gain (Q₁): {gain_result.estimated_single_photon_gain:.6f}")
    print(f"    Multi-Photon Fraction: {gain_result.multi_photon_fraction:.4f}")
    
    print("\n[4] Secret Key Rate Calculation...")
    
    key_rate = SecretKeyRate()
    
    rate_result = key_rate.calculate(
        signal_gain=gain_result.signal_gain,
        signal_qber=params['detector_error_rate'],
        single_photon_gain=gain_result.estimated_single_photon_gain,
        single_photon_error=params['detector_error_rate'],
        n_pulses=params['n_pulses'],
        finite_key=True
    )
    
    print(f"    Secret Key Rate: {rate_result.secret_key_rate:.8f} bits/pulse")
    print(f"    Rate per sifted bit: {rate_result.rate_per_sifted:.8f}")
    print(f"    Is Viable: {rate_result.is_viable}")
    
    print("\n" + "=" * 60)
    print("Demo Complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
