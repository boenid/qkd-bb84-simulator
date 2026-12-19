"""
Plotting functions for QKD simulation results
"""

import numpy as np
from typing import List, Tuple, Dict, Optional

try:
    import matplotlib.pyplot as plt
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
    plt = None


def plot_key_rate_vs_distance(
    distances: List[float],
    classic_rates: List[float],
    decoy_rates: List[float],
    title: str = "Secret Key Rate vs Distance",
    save_path: Optional[str] = None
):
    """Plot secret key rate vs distance for both protocols."""
    if not HAS_MATPLOTLIB:
        print("Matplotlib not available. Skipping plot.")
        return
    
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(distances, classic_rates, 'b-o', label='Classic BB84', markersize=4)
    ax.plot(distances, decoy_rates, 'r-s', label='Decoy-State BB84', markersize=4)
    ax.set_xlabel('Distance (km)', fontsize=12)
    ax.set_ylabel('Secret Key Rate (bits/pulse)', fontsize=12)
    ax.set_title(title, fontsize=14)
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    ax.set_yscale('log')
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.show()


def plot_qber_vs_distance(
    distances: List[float],
    classic_qber: List[float],
    decoy_qber: List[float],
    title: str = "QBER vs Distance",
    save_path: Optional[str] = None
):
    """Plot QBER vs distance."""
    if not HAS_MATPLOTLIB:
        print("Matplotlib not available. Skipping plot.")
        return
    
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(distances, classic_qber, 'b-o', label='Classic BB84', markersize=4)
    ax.plot(distances, decoy_qber, 'r-s', label='Decoy-State BB84', markersize=4)
    ax.axhline(y=0.11, color='g', linestyle='--', label='Max tolerable QBER (11%)')
    ax.set_xlabel('Distance (km)', fontsize=12)
    ax.set_ylabel('Quantum Bit Error Rate', fontsize=12)
    ax.set_title(title, fontsize=14)
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.show()


def plot_pns_detection(
    distances: List[float],
    pns_evidence: List[float],
    threshold: float = 0.3,
    title: str = "PNS Attack Detection",
    save_path: Optional[str] = None
):
    """Plot PNS attack detection evidence."""
    if not HAS_MATPLOTLIB:
        print("Matplotlib not available. Skipping plot.")
        return
    
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(distances, pns_evidence, 'r-o', markersize=4)
    ax.axhline(y=threshold, color='g', linestyle='--', label=f'Detection Threshold ({threshold})')
    ax.set_xlabel('Distance (km)', fontsize=12)
    ax.set_ylabel('PNS Evidence Score', fontsize=12)
    ax.set_title(title, fontsize=14)
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.show()


def plot_gain_comparison(
    distances: List[float],
    signal_gains: List[float],
    decoy_gains: List[float],
    title: str = "Gain Comparison (Decoy Analysis)",
    save_path: Optional[str] = None
):
    """Plot signal and decoy gains."""
    if not HAS_MATPLOTLIB:
        print("Matplotlib not available. Skipping plot.")
        return
    
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.semilogy(distances, signal_gains, 'b-o', label='Signal Gain (Q_μ)', markersize=4)
    ax.semilogy(distances, decoy_gains, 'r-s', label='Decoy Gain (Q_ν)', markersize=4)
    ax.set_xlabel('Distance (km)', fontsize=12)
    ax.set_ylabel('Gain', fontsize=12)
    ax.set_title(title, fontsize=14)
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.show()


def plot_comparison(
    results: Dict,
    title: str = "BB84 Protocol Comparison",
    save_path: Optional[str] = None
):
    """Comprehensive comparison plot."""
    if not HAS_MATPLOTLIB:
        print("Matplotlib not available. Skipping plot.")
        return
    
    distances = results.get('distances', [])
    if not distances:
        print("No distances data available for plotting.")
        return
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    if 'classic_qber' in results:
        axes[0, 0].plot(distances, results['classic_qber'], 'b-o', label='Classic', markersize=3)
        axes[0, 0].plot(distances, results['decoy_qber'], 'r-s', label='Decoy', markersize=3)
        axes[0, 0].set_xlabel('Distance (km)')
        axes[0, 0].set_ylabel('QBER')
        axes[0, 0].set_title('QBER vs Distance')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)
    
    if 'classic_rates' in results:
        axes[0, 1].plot(distances, results['classic_rates'], 'b-o', label='Classic', markersize=3)
        axes[0, 1].plot(distances, results['decoy_rates'], 'r-s', label='Decoy', markersize=3)
        axes[0, 1].set_xlabel('Distance (km)')
        axes[0, 1].set_ylabel('Key Rate')
        axes[0, 1].set_title('Secret Key Rate vs Distance')
        axes[0, 1].set_yscale('log')
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)
    
    if 'signal_gains' in results and 'decoy_gains' in results:
        axes[1, 0].semilogy(distances, results['signal_gains'], 'b-o', label='Signal', markersize=3)
        axes[1, 0].semilogy(distances, results['decoy_gains'], 'r-s', label='Decoy', markersize=3)
        axes[1, 0].set_xlabel('Distance (km)')
        axes[1, 0].set_ylabel('Gain')
        axes[1, 0].set_title('Gain Comparison')
        axes[1, 0].legend()
        axes[1, 0].grid(True, alpha=0.3)
    
    if 'pns_evidence' in results:
        axes[1, 1].plot(distances, results['pns_evidence'], 'g-o', markersize=3)
        threshold = results.get('pns_threshold', 0.3)
        axes[1, 1].axhline(y=threshold, color='r', linestyle='--')
        axes[1, 1].set_xlabel('Distance (km)')
        axes[1, 1].set_ylabel('PNS Evidence')
        axes[1, 1].set_title('PNS Detection')
        axes[1, 1].grid(True, alpha=0.3)
    
    fig.suptitle(title, fontsize=16)
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.show()


def plot_intensity_optimization(
    mu_values: List[float],
    nu_values: List[float],
    rates: np.ndarray,
    title: str = "Intensity Optimization",
    save_path: Optional[str] = None
):
    """Plot intensity optimization heatmap."""
    if not HAS_MATPLOTLIB:
        print("Matplotlib not available. Skipping plot.")
        return
    
    fig, ax = plt.subplots(figsize=(10, 8))
    X, Y = np.meshgrid(mu_values, nu_values)
    contour = ax.contourf(X, Y, rates.T, levels=20, cmap='viridis')
    plt.colorbar(contour, label='Key Rate')
    ax.set_xlabel('Signal Intensity (μ)', fontsize=12)
    ax.set_ylabel('Decoy Intensity (ν)', fontsize=12)
    ax.set_title(title, fontsize=14)
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.show()
