# Nombre: 4_Gestion_Operarios.py
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Gestion de operarios", layout="wide")

st.title("Gestion de operarios")

# Aquí va el código de subir archivos y mostrar tabla
archivos = st.file_uploader("Selecciona tus archivos", type=["txt"], accept_multiple_files=True)
if archivos:
    st.success(f"{len(archivos)} archivo(s) cargado(s)")
