"""Visualization module"""

from .plots import plot_key_rate_vs_distance, plot_qber_vs_distance, plot_comparison
from .interactive import create_dashboard

__all__ = [
    "plot_key_rate_vs_distance",
    "plot_qber_vs_distance", 
    "plot_comparison",
    "create_dashboard",
]
