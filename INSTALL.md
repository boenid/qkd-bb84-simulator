# BB84 QKD Simulator - Kurulum

## Sanal Ortam Oluşturma

```bash
# 1. Proje dizinine git
cd qkd_bb84_simulator

# 2. Virtual environment oluştur (Linux/macOS)
python3 -m venv venv

# 3. Activate et (Linux/macOS)
source venv/bin/activate

# Windows'da:
# venv\Scripts\activate

# 4. Bağımlılıkları yükle
pip install -r requirements.txt
```

## Alternatif (virtualenv)

```bash
pip install virtualenv
virtualenv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Sanal Ortamı Kullanma

```bash
# Her çalıştırmadan önce
source venv/bin/activate

# Demo çalıştır
python examples/basic_demo.py

# Testleri çalıştır
pytest tests/

# Deactivate
deactivate
```

## Bağımlılıklar

- numpy>=1.24.0
- scipy>=1.11.0
- matplotlib>=3.7.0
- plotly>=5.18.0
- streamlit>=1.30.0
- qiskit>=0.45.0
- qiskit-aer>=0.13.0
- pandas>=2.0.0
- tqdm>=4.65.0
- pytest>=7.4.0
