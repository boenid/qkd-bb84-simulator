"""
Interactive dashboard using Streamlit
"""

try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False
    st = None

import numpy as np
from typing import Dict, List


def create_dashboard(
    results: Dict,
    title: str = "BB84 QKD Simulator Dashboard"
):
    """
    Create interactive Streamlit dashboard.
    
    Args:
        results: Simulation results dictionary
        title: Dashboard title
    """
    if not HAS_STREAMLIT:
        print("Streamlit not available. Install with: pip install streamlit")
        print("To run dashboard: streamlit run src/visualization/interactive.py")
        return
    
    st.set_page_config(page_title=title, layout="wide")
    
    st.title(title)
    
    st.sidebar.header("Simulation Parameters")
    
    if 'parameters' in results:
        params = results['parameters']
        st.sidebar.write("**Protocol Settings:**")
        st.sidebar.write(f"- Signal Intensity (μ): {params.get('mu', 'N/A')}")
        st.sidebar.write(f"- Decoy Intensity (ν): {params.get('nu', 'N/A')}")
        st.sidebar.write(f"- Distance: {params.get('distance', 'N/A')} km")
        st.sidebar.write(f"- Block Size: {params.get('n_pulses', 'N/A')}")
    
    st.divider()
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Secret Key Rate")
        if 'distances' in results and 'decoy_rates' in results:
            st.line_chart(results['decoy_rates'])
    
    with col2:
        st.subheader("QBER")
        if 'distances' in results and 'decoy_qber' in results:
            st.line_chart(results['decoy_qber'])
    
    st.divider()
    
    st.subheader("Protocol Comparison")
    
    if 'classic_rates' in results and 'decoy_rates' in results:
        comparison_data = {
            'Classic BB84': results['classic_rates'],
            'Decoy BB84': results['decoy_rates']
        }
        st.line_chart(comparison_data)
    
    st.divider()
    
    st.subheader("Statistics")
    
    if 'summary' in results:
        summary = results['summary']
        cols = st.columns(3)
        
        for i, (key, value) in enumerate(summary.items()):
            with cols[i % 3]:
                st.metric(key, f"{value:.6f}" if isinstance(value, float) else value)
    
    st.divider()
    
    st.subheader("PNS Attack Detection")
    
    if 'pns_evidence' in results:
        threshold = results.get('pns_threshold', 0.3)
        
        detected = any(evidence > threshold for evidence in results['pns_evidence'])
        
        if detected:
            st.error("PNS Attack Detected!")
        else:
            st.success("No PNS Attack Detected")
        
        st.bar_chart(results['pns_evidence'])


def run_dashboard():
    """Run the Streamlit dashboard"""
    import sys
    
    if len(sys.argv) > 1:
        import pickle
        with open(sys.argv[1], 'rb') as f:
            results = pickle.load(f)
    else:
        results = {}
    
    create_dashboard(results)


if __name__ == "__main__":
    run_dashboard()
