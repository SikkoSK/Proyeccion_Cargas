# Nombre: 3_Historial_Proyecciones.py
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Historial de proyecciones", layout="wide")

st.title("Historial de proyecciones")

# Cuerpo
st.markdown('<div class="section-title">📁 Historial de Proyecciones</div>', unsafe_allow_html=True)

col_hist1, col_hist2 = st.columns(2)

with col_hist1:
    st.markdown("""
    <div class="fake-box">
    <b>Proyecciones recientes</b><br><br>
    <table style="width:100%; border-collapse: collapse;">
        <tr>
            <th align="left">Fecha</th>
            <th align="right">Cargas</th>
        </tr>
        <tr>
            <td>17-05-2025</td>
            <td align="right">7</td>
        </tr>
        <tr>
            <td>16-05-2025</td>
            <td align="right">6</td>
        </tr>
        <tr>
            <td>15-05-2025</td>
            <td align="right">9</td>
        </tr>
    </table>
    </div>
    """, unsafe_allow_html=True)

with col_hist2:
    st.markdown("""
    <div class="fake-box">
    <b>Lotes de trabajo</b><br><br>
    <table style="width:100%; border-collapse: collapse;">
        <tr>
            <th align="left">Lote</th>
            <th align="right">Fecha de recepción</th>
        </tr>
        <tr>
            <td>3311DC202505069</td>
            <td align="right">14-05-2025</td>
        </tr>
        <tr>
            <td>3311DC202505076</td>
            <td align="right">14-05-2025</td>
        </tr>
        <tr>
            <td>3311DC202505078</td>
            <td align="right">14-05-2025</td>
        </tr>
    </table>
    </div>
    """, unsafe_allow_html=True)
