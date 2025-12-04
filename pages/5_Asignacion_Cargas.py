# Nombre: 5_Asignacion_Cargas.py
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Asignacion de cargas", layout="wide")

st.title("Asignacion de cargas")

# Aquí va el código de subir archivos y mostrar tabla
archivos = st.file_uploader("Selecciona tus archivos", type=["txt"], accept_multiple_files=True)
if archivos:
    st.success(f"{len(archivos)} archivo(s) cargado(s)")