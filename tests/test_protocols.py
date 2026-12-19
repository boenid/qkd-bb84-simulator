"""
Tests for BB84 QKD Simulator
"""

import pytest
import numpy as np
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.physics.photon_source import WeakCoherentPulse, PulseType
from src.physics.quantum_channel import QuantumChannel
from src.physics.detector import ThresholdDetector
from src.protocols.classic_bb84 import ClassicBB84
from src.protocols.decoy_bb84 import DecoyBB84
from src.security.gain_analysis import GainAnalysis
from src.security.secret_key_rate import SecretKeyRate, binary_entropy
from src.security.finite_key import ChernoffBounds, FiniteKeyAnalysis


class TestPhotonSource:
    """Test photon source"""
    
    def test_poisson_distribution(self):
        source = WeakCoherentPulse(signal_intensity=0.5, decoy_intensity=0.1)
        
        photon_number = source.photon_number_poisson(0.5)
        assert isinstance(photon_number, (int, np.integer))
        assert photon_number >= 0
    
    def test_pulse_generation(self):
        source = WeakCoherentPulse()
        
        pulse = source.generate_pulse(PulseType.SIGNAL, 0, 1)
        
        assert pulse.pulse_type == PulseType.SIGNAL
        assert pulse.polarization == (0, 1)


class TestQuantumChannel:
    """Test quantum channel"""
    
    def test_transmittance(self):
        channel = QuantumChannel(distance_km=50, loss_db_per_km=0.2)
        
        expected_T = 10 ** (-0.2 * 50 / 10)
        assert np.isclose(channel.transmittance, expected_T)
    
    def test_channel_update(self):
        channel = QuantumChannel(distance_km=50)
        channel.update_distance(100)
        
        assert channel.distance_km == 100


class TestDetector:
    """Test photon detector"""
    
    def test_detection(self):
        detector = ThresholdDetector(efficiency=0.1, dark_count_rate=1e-5)
        
        result = detector.detect(photon_number=1, polarization=(0, 1))
        
        assert result is not None


class TestClassicBB84:
    """Test Classic BB84 protocol"""
    
    def test_basic_execution(self):
        protocol = ClassicBB84(
            n_pulses=1000,
            signal_intensity=0.5,
            distance_km=10,
            seed=42
        )
        
        result = protocol.run()
        
        assert result.raw_key_length > 0
        assert result.sifted_key_length >= 0
        assert 0 <= result.qber <= 1


class TestDecoyBB84:
    """Test Decoy BB84 protocol"""
    
    def test_basic_execution(self):
        protocol = DecoyBB84(
            n_pulses=1000,
            signal_intensity=0.5,
            decoy_intensity=0.1,
            distance_km=10,
            seed=42
        )
        
        result = protocol.run()
        
        assert result.raw_key_length > 0
        assert result.signal_gain >= 0
        assert result.decoy_gain >= 0
    
    def test_pns_detection(self):
        protocol = DecoyBB84(
            n_pulses=10000,
            signal_intensity=0.6,
            decoy_intensity=0.1,
            distance_km=50,
            seed=42
        )
        
        result = protocol.run()
        
        assert isinstance(result.pns_detected, bool)


class TestGainAnalysis:
    """Test gain analysis"""
    
    def test_gain_calculation(self):
        analysis = GainAnalysis(
            signal_intensity=0.5,
            decoy_intensity=0.1,
            detector_efficiency=0.1,
            dark_count_rate=1e-5,
            channel_transmittance=0.01
        )
        
        result = analysis.calculate_all_gains()
        
        assert result.signal_gain >= 0
        assert result.decoy_gain >= 0
        assert result.signal_gain >= result.decoy_gain
    
    def test_single_photon_estimation(self):
        analysis = GainAnalysis(
            signal_intensity=0.5,
            decoy_intensity=0.1
        )
        
        q1 = analysis.estimate_single_photon_gain(0.01, 0.005)
        
        assert q1 >= 0


class TestSecretKeyRate:
    """Test secret key rate calculation"""
    
    def test_binary_entropy(self):
        assert np.isclose(binary_entropy(0.5), 1.0)
        assert np.isclose(binary_entropy(0.0), 0.0)
        assert np.isclose(binary_entropy(1.0), 0.0)
    
    def test_key_rate_calculation(self):
        calc = SecretKeyRate()
        
        result = calc.calculate(
            signal_gain=0.01,
            signal_qber=0.02,
            single_photon_gain=0.005,
            single_photon_error=0.01
        )
        
        assert result.secret_key_rate >= 0
        assert result.is_viable == (result.secret_key_rate > 0)


class TestFiniteKey:
    """Test finite key analysis"""
    
    def test_chernoff_bounds(self):
        upper = ChernoffBounds.observed_to_expected_upper(0.1, 1000, 1e-10)
        lower = ChernoffBounds.observed_to_expected_lower(0.1, 1000, 1e-10)
        
        assert upper >= 0.1
        assert lower <= 0.1


def test_integration():
    """Integration test: full protocol simulation"""
    classic = ClassicBB84(
        n_pulses=5000,
        signal_intensity=0.5,
        distance_km=30,
        seed=42
    )
    
    decoy = DecoyBB84(
        n_pulses=5000,
        signal_intensity=0.5,
        decoy_intensity=0.1,
        distance_km=30,
        seed=42
    )
    
    c_result = classic.run()
    d_result = decoy.run()
    
    assert c_result.sifted_key_length > 0
    assert d_result.sifted_key_length > 0
    
    transmittance = 10 ** (-0.2 * 30 / 10)
    gain_analysis = GainAnalysis(
        signal_intensity=0.5,
        decoy_intensity=0.1,
        channel_transmittance=transmittance
    )
    
    gain_result = gain_analysis.calculate_all_gains()
    
    key_rate = SecretKeyRate()
    rate_result = key_rate.calculate(
        signal_gain=gain_result.signal_gain,
        signal_qber=0.015,
        single_photon_gain=gain_result.estimated_single_photon_gain,
        single_photon_error=0.015
    )
    
    assert rate_result.secret_key_rate >= 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
