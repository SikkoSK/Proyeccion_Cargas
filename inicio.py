import streamlit as st

# Titulo
st.set_page_config(page_title="Sistema de Proyección de Cargas", 
                   page_icon="🏠", 
                   layout="wide")

# mensaje simple
st.markdown('<h1 style="text-align:center; color:#00796b;">Sistema de Proyección de Cargas</h1>', unsafe_allow_html=True)

st.markdown("""
<div style="background-color:#e0f7fa; padding:10px; border-radius:8px;">
    <span style=color:#1A2924;">
    <br>
    Bienvenido al sistema proyección de cargas.<br>
    Use el menú lateral para acceder a los distintos módulos: </span>       
</div>
""", unsafe_allow_html=True)


#firma
st.markdown(
    """
    <style>
    .footer {
     position: fixed;
        bottom: 0;
        left: 50%;
        transform: translateX(-50%);
        font-size: 11px;
        color: gray;
        background-color: transparent;
        text-align: center;
        padding: 5px 0;
        width: 100%;
    }
    </style>
    <div class="footer">  
    Autor: Richard Samuel Quispe Sillo — 2025
    </div>
    """,
    unsafe_allow_html=True
)

