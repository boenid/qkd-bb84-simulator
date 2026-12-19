# BB84 QKD Simulator with Decoy-State Protocol

Quantum Key Distribution (QKD) simulator implementing BB84 protocol with decoy-state technique and PNS attack analysis.

## Features

- **Classic BB84**: Standard BB84 protocol implementation
- **Decoy-State BB84**: Three-intensity protocol (signal, decoy, vacuum) for PNS detection
- **PNS Attack Simulation**: Photon Number Splitting attack modeling
- **Finite-Key Analysis**: Chernoff bounds for finite key security
- **Secret Key Rate Calculation**: Comprehensive key rate formulas
- **Visualization**: Plots and interactive dashboard

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

```python
from src.protocols.classic_bb84 import ClassicBB84
from src.protocols.decoy_bb84 import DecoyBB84

# Run Classic BB84
classic = ClassicBB84(n_pulses=100000, distance_km=50, seed=42)
result = classic.run()

# Run Decoy BB84
decoy = DecoyBB84(n_pulses=100000, distance_km=50, seed=42)
result = decoy.run()
```

## Examples

```bash
# Basic demo
python examples/basic_demo.py

# Distance sweep (0-100km)
python examples/distance_sweep.py

# Intensity optimization
python examples/parameter_optimization.py
```

## Project Structure

```
qkd_bb84_simulator/
├── src/
│   ├── physics/          # Photon source, channel, detector
│   ├── protocols/        # BB84 implementations
│   ├── attacks/          # PNS, intercept-resend attacks
│   ├── security/         # Gain analysis, finite-key, key rate
│   ├── analysis/         # Protocol comparison
│   └── visualization/    # Plots and dashboard
├── examples/             # Demo scripts
└── requirements.txt
```

## Parameters

| Parameter | Description | Typical Value |
|-----------|-------------|---------------|
| μ | Signal intensity | 0.4-0.6 |
| ν | Decoy intensity | 0.1-0.2 |
| η | Detector efficiency | 0.1-0.2 |
| α | Channel loss (dB/km) | 0.2 |
| L | Distance (km) | 0-100 |
| N | Block size | 10⁶-10⁸ |

## Key Formulas

**Poisson Distribution**: P(n|μ) = μⁿe^(-μ)/n!

**Gain**: Q_μ = Σ P(n|μ) × Y_n

**Secret Key Rate**: R ≥ q[Q₁(1-H(e₁)) - Q_μfH(E_μ)]

## License

MIT
