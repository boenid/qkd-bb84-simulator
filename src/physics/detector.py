"""
Detector Module
Threshold photon detector model for Bob
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, Tuple
from enum import Enum


class DetectionResult(Enum):
    """Detector output"""
    CLICK = "click"
    NO_CLICK = "no_click"


@dataclass
class MeasurementResult:
    """Result of photon detection"""
    detection: DetectionResult
    basis: int
    bit: Optional[int]
    is_background: bool


class ThresholdDetector:
    """
    Threshold photon detector model.
    
    Simplifies detection to binary outcome: click or no-click
    """
    
    def __init__(
        self,
        efficiency: float = 0.1,
        dark_count_rate: float = 1e-5,
        detector_error_rate: float = 0.01,
        time_resolution: float = 1e-9
    ):
        """
        Initialize threshold detector.
        
        Args:
            efficiency: Detector quantum efficiency (η)
            dark_count_rate: Dark count probability per pulse
            detector_error_rate: Detector intrinsic error rate
            time_resolution: Time resolution in seconds
        """
        self.eta = efficiency
        self.p_dark = dark_count_rate
        self.e_d = detector_error_rate
        self.time_resolution = time_resolution
        
        self._rng = np.random.default_rng()
        
        self._total_clicks = 0
        self._total_pulses = 0
    
    def set_seed(self, seed: int):
        """Set random seed"""
        self._rng = np.random.default_rng(seed)
    
    def detect(
        self, 
        photon_number: int, 
        polarization: Tuple[int, int],
        channel_transmittance: float = 1.0
    ) -> MeasurementResult:
        """
        Detect incoming photons.
        
        Model:
        - Signal click probability: P(click|signal) = 1 - (1-p_dark)(1-ηT)^n
        - Background click probability: P(click|background) = p_dark
        
        Args:
            photon_number: Number of photons arriving at detector
            polarization: Original polarization (basis, bit)
            channel_transmittance: Channel transmittance
            
        Returns:
            MeasurementResult
        """
        self._total_pulses += 1
        
        if photon_number == 0:
            if self._rng.random() < self.p_dark:
                self._total_clicks += 1
                return MeasurementResult(
                    detection=DetectionResult.CLICK,
                    basis=polarization[0],
                    bit=None,
                    is_background=True
                )
            return MeasurementResult(
                detection=DetectionResult.NO_CLICK,
                basis=polarization[0],
                bit=None,
                is_background=False
            )
        
        p_signal_detect = 1 - (1 - self.p_dark) * ((1 - self.eta * channel_transmittance) ** photon_number)
        
        if self._rng.random() < p_signal_detect:
            self._total_clicks += 1
            
            bit = polarization[1]
            if self._rng.random() < self.e_d:
                bit = 1 - bit
            
            return MeasurementResult(
                detection=DetectionResult.CLICK,
                basis=polarization[0],
                bit=bit,
                is_background=False
            )
        
        return MeasurementResult(
            detection=DetectionResult.NO_CLICK,
            basis=polarization[0],
            bit=None,
            is_background=False
        )
    
    def detect_batch(self, results: list, channel_transmittance: float = 1.0) -> list:
        """
        Detect a batch of channel results.
        
        Args:
            results: List of ChannelResult objects
            channel_transmittance: Channel transmittance
            
        Returns:
            List of MeasurementResult objects
        """
        measurements = []
        for result in results:
            if result.transmitted:
                measurement = self.detect(
                    photon_number=result.photon_number,
                    polarization=result.polarization,
                    channel_transmittance=channel_transmittance
                )
            else:
                measurement = self.detect(
                    photon_number=0,
                    polarization=result.polarization,
                    channel_transmittance=channel_transmittance
                )
            measurements.append(measurement)
        return measurements
    
    @property
    def detection_probability(self) -> float:
        """Get overall detection probability"""
        if self._total_pulses == 0:
            return 0.0
        return self._total_clicks / self._total_pulses
    
    def reset_stats(self):
        """Reset detection statistics"""
        self._total_clicks = 0
        self._total_pulses = 0


class PolarizationDetector(ThresholdDetector):
    """Detector with polarization analysis capability"""
    
    def __init__(self, basis: int = 0, **kwargs):
        """
        Initialize polarization sensitive detector.
        
        Args:
            basis: 0 for Z-basis, 1 for X-basis
            **kwargs: Arguments for ThresholdDetector
        """
        super().__init__(**kwargs)
        self.basis = basis
