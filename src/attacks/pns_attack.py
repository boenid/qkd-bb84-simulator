"""
PNS Attack (Photon Number Splitting Attack)
Eve splits multi-photon pulses and keeps one photon
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Tuple, Optional, List

from ..physics.photon_source import Pulse, PulseType
from ..physics.quantum_channel import ChannelResult


@dataclass
class PNSResult:
    """Result of PNS attack"""
    total_pulses: int = 0
    multi_photon_pulses: int = 0
    single_photon_pulses: int = 0
    vacuum_pulses: int = 0
    
    photons_stolen: int = 0
    photons_forwarded: int = 0
    
    eve_basis: List[int] = field(default_factory=list)
    eve_bits: List[int] = field(default_factory=list)
    
    information_gain: float = 0.0
    disturbance_introduced: float = 0.0


class PNSAttack:
    """
    Photon Number Splitting (PNS) Attack.
    
    Eve intercepts pulses and:
    1. For multi-photon pulses: splits off one photon, forwards remainder
    2. For single-photon pulses: blocks or measures in random basis
    3. For vacuum pulses: forwards as-is
    
    This attack is particularly effective against weak coherent pulse
    sources that may emit multi-photon pulses.
    """
    
    def __init__(
        self,
        attack_efficiency: float = 1.0,
        eve_basis_probability: float = 0.5,
        seed: Optional[int] = None
    ):
        """
        Initialize PNS attack.
        
        Args:
            attack_efficiency: Eve's ability to split photons (0-1)
            eve_basis_probability: Probability Eve chooses X basis
            seed: Random seed
        """
        self.attack_efficiency = attack_efficiency
        self.p_x = eve_basis_probability
        self.p_z = 1 - eve_basis_probability
        
        self._rng = np.random.default_rng(seed)
        
        self._reset_stats()
    
    def _reset_stats(self):
        """Reset attack statistics"""
        self.total_pulses = 0
        self.multi_photon_pulses = 0
        self.single_photon_pulses = 0
        self.vacuum_pulses = 0
        self.photons_stolen = 0
        self.photons_forwarded = 0
        self.eve_basis = []
        self.eve_bits = []
    
    def attack_pulse(self, pulse: Pulse):
        """
        Perform PNS attack on a single pulse.
        
        Args:
            pulse: Original pulse from Alice
            
        Returns:
            Tuple of (forwarded_pulse, stolen_photon_data)
            - forwarded_pulse: Pulse forwarded to Bob
            - stolen_photon_data: (basis, bit) if photon was stolen, None otherwise
        """
        self.total_pulses += 1
        
        n_photons = pulse.photon_number
        
        if n_photons == 0:
            self.vacuum_pulses += 1
            
            return ChannelResult(
                transmitted=True,
                photon_number=0,
                polarization_flipped=False,
                polarization=pulse.polarization,
                loss_mode='transmitted'
            ), None
        
        if n_photons >= 2:
            self.multi_photon_pulses += 1
            
            if self._rng.random() < self.attack_efficiency:
                stolen_photons = 1
                forwarded_photons = n_photons - stolen_photons
                
                self.photons_stolen += stolen_photons
                self.photons_forwarded += forwarded_photons
                
                eve_basis = 0 if self._rng.random() < self.p_x else 1
                eve_bit = pulse.polarization[1]
                
                self.eve_basis.append(eve_basis)
                self.eve_bits.append(eve_bit)
                
                forwarded = ChannelResult(
                    transmitted=True,
                    photon_number=forwarded_photons,
                    polarization_flipped=False,
                    polarization=pulse.polarization,
                    loss_mode='transmitted'
                )
                
                stolen_data = (eve_basis, eve_bit)
                
                return forwarded, stolen_data  # type: ignore
            else:
                self.photons_forwarded += n_photons
                
                return ChannelResult(
                    transmitted=True,
                    photon_number=n_photons,
                    polarization_flipped=False,
                    polarization=pulse.polarization,
                    loss_mode='transmitted'
                ), None
        
        self.single_photon_pulses += 1
        self.photons_forwarded += 1
        
        return ChannelResult(
            transmitted=True,
            photon_number=1,
            polarization_flipped=False,
            polarization=pulse.polarization,
            loss_mode='transmitted'
        ), None
    
    def attack_batch(self, pulses: List[Pulse]) -> Tuple[List[ChannelResult], List[Optional[Tuple]]]:
        """
        Perform PNS attack on a batch of pulses.
        
        Args:
            pulses: List of pulses
            
        Returns:
            Tuple of (forwarded_results, stolen_data_list)
        """
        forwarded = []
        stolen = []
        
        for pulse in pulses:
            fwd, stl = self.attack_pulse(pulse)
            forwarded.append(fwd)
            stolen.append(stl)
        
        return forwarded, stolen
    
    def get_results(self) -> PNSResult:
        """
        Get attack statistics.
        
        Returns:
            PNSResult with statistics
        """
        information_gain = 0
        if self.total_pulses > 0:
            information_gain = self.multi_photon_pulses / self.total_pulses
        
        return PNSResult(
            total_pulses=self.total_pulses,
            multi_photon_pulses=self.multi_photon_pulses,
            single_photon_pulses=self.single_photon_pulses,
            vacuum_pulses=self.vacuum_pulses,
            photons_stolen=self.photons_stolen,
            photons_forwarded=self.photons_forwarded,
            eve_basis=self.eve_basis,
            eve_bits=self.eve_bits,
            information_gain=information_gain,
            disturbance_introduced=0.0
        )
    
    def reset(self):
        """Reset attack state"""
        self._reset_stats()


class IndividualPNSAttack(PNSAttack):
    """Individual PNS attack - Eve attacks each pulse independently"""
    pass


class CollectivePNSAttack(PNSAttack):
    """
    Collective PNS attack - Eve stores photons and measures later
    after basis announcement
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.stolen_photons_storage = []
    
    def attack_pulse(self, pulse: Pulse):
        result, stolen = super().attack_pulse(pulse)
        
        if stolen is not None:
            self.stolen_photons_storage.append({
                'polarization': pulse.polarization,
                'intensity': pulse.intensity,
                'pulse_type': pulse.pulse_type
            })
        
        return result, stolen
    
    def measure_after_sifting(self, alice_bases: List[int], alice_bits: List[int]):
        """
        Measure stolen photons after basis sifting.
        
        Eve only keeps photons where she guessed the correct basis.
        """
        measured_bits = []
        
        for i, (eve_basis, eve_bit) in enumerate(zip(self.eve_basis, self.eve_bits)):
            if i < len(alice_bases):
                if eve_basis == alice_bases[i]:
                    measured_bits.append(eve_bit)
        
        return measured_bits
