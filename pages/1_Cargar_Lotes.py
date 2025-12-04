import streamlit as st
import pandas as pd
import io
import psycopg2

# ====================================================
# Configuración de página
# ====================================================
st.set_page_config(page_title="Cargar Lotes", layout="wide")
st.markdown("<h2 style='margin-bottom: 0px;'>📥 Cargar Lotes</h2>", unsafe_allow_html=True)

# ====================================================
# Conexión BD
# ====================================================
def conectar_bd():
    try:
        conn = psycopg2.connect(
            host="localhost",
            database="di_comunicados",
            user="postgres",
            password="MySQL2025",
            options='-c client_encoding=UTF8'
        )
        return conn
    except Exception as e:
        st.error(f"Error conectando a la base de datos: {e}")
        return None


# ====================================================
# Dividir UI
# ====================================================
col1, col2 = st.columns(2)

# Lista general de NIS
todos_nis = []

# ====================================================
# COLUMNA IZQUIERDA — Cargar archivos
# ====================================================
with col1:
    archivos = st.file_uploader(
        "",
        type=["txt"],
        accept_multiple_files=True
    )

    if archivos:
        if "archivos_cargados" not in st.session_state:
            st.session_state["archivos_cargados"] = []

        for archivo in archivos:
            contenido = archivo.getvalue()

            # Evitar cargas duplicadas
            if not any(a["nombre"] == archivo.name for a in st.session_state["archivos_cargados"]):
                st.session_state["archivos_cargados"].append({
                    "nombre": archivo.name,
                    "contenido": contenido
                })

        st.success(f"{len(archivos)} archivo(s) cargado(s)")


# ====================================================
# COLUMNA DERECHA — mensaje inicial si no hay archivos
# ====================================================
with col2:
    if "archivos_cargados" not in st.session_state or not st.session_state["archivos_cargados"]:
        st.markdown(
            """
            <div style='text-align:center; margin-top:60px; color:gray;'>
                <h4>📂 Seleccione su(s) archivo(s)</h4>
                <p>Los archivos cargados se mostrarán aquí.</p>
            </div>
            """,
            unsafe_allow_html=True
        )


# ====================================================
# SI EXISTEN ARCHIVOS CARGADOS
# ====================================================
if "archivos_cargados" in st.session_state and st.session_state["archivos_cargados"]:

    total_registros = 0
    filas_html = []

    # Procesar cada archivo
    for archivo in st.session_state["archivos_cargados"]:
        df = pd.read_csv(io.BytesIO(archivo["contenido"]), delimiter="\t", encoding="utf-8")
        lote = archivo["nombre"].replace(".txt", "")
        registros = len(df)
        total_registros += registros

        filas_html.append(
            f"<tr>"
            f"<td style='border:1px solid #777; padding:4px;'>{lote}</td>"
            f"<td style='border:1px solid #777; padding:4px; text-align:right;'>{registros}</td>"
            f"</tr>"
        )

        # Guardar NIS
        if "NIS" in df.columns:
            todos_nis.extend(df["NIS"].astype(str).str.strip().tolist())

    # ==========================================================
    # TABLA IZQUIERDA — Resumen por archivo
    # ==========================================================
    col1.markdown(
        f"""
        <div style='background-color:#E8F5E9; padding:12px; border-radius:6px; margin-top:10px;'>
            <b style="color:#005f3c;">Lotes cargados:</b><br><br>
            <table style="width:100%; border-collapse: collapse; border:1px solid #777; color:#000;">
                <tr style='background-color:#f2f2f2;'>
                    <th style='border:1px solid #777; padding:4px; text-align:left;'>Lote</th>
                    <th style='border:1px solid #777; padding:4px; text-align:right;'>Registros</th>
                </tr>
                {''.join(filas_html)}
                <tr>
                    <td style='border:1px solid #777; padding:4px;'><b>Total</b></td>
                    <td style='border:1px solid #777; padding:4px; text-align:right;'><b>{total_registros}</b></td>
                </tr>
            </table>
        </div>
        """,
        unsafe_allow_html=True
    )

    # ==========================================================
    # TABLA DERECHA — Resumen por sector desde BD
    # ==========================================================
    if todos_nis:

        # Convertir NIS a entero
        nis_int = []
        for n in todos_nis:
            try:
                nis_int.append(int(n))
            except:
                pass

        if nis_int:

            conn = conectar_bd()
            if conn:

                try:
                    query = """
                        SELECT codigo_sector, COUNT(*) AS cantidad, ARRAY_AGG(nis)
                        FROM staging.registro
                        WHERE nis = ANY(%s)
                        GROUP BY codigo_sector
                        ORDER BY codigo_sector;
                    """

                    cur = conn.cursor()
                    cur.execute(query, (nis_int,))
                    resultados = cur.fetchall()

                    # Conteo NIS encontrados
                    nis_encontrados = []
                    for _, _, lista in resultados:
                        nis_encontrados.extend(lista)

                    no_reg = len(nis_int) - len(nis_encontrados)

                    filas_sector = ""
                    for sector, cant, _ in resultados:
                        filas_sector += (
                            f"<tr>"
                            f"<td style='border:1px solid #777; padding:4px;'>{sector}</td>"
                            f"<td style='border:1px solid #777; padding:4px; text-align:right;'>{cant}</td>"
                            f"</tr>"
                        )

                    if no_reg > 0:
                        filas_sector += (
                            f"<tr>"
                            f"<td style='border:1px solid #777; padding:4px;'>NR</td>"
                            f"<td style='border:1px solid #777; padding:4px; text-align:right;'>{no_reg}</td>"
                            f"</tr>"
                        )

                    col2.markdown(
                        f"""
                        <div style='background-color:#E8F5E9; padding:12px; border-radius:6px; margin-top:10px;'>
                            <b style="color:#005f3c;">Registros por sector:</b><br><br>
                            <table style="width:100%; border-collapse: collapse; border:1px solid #777; color:#000;">
                                <tr style='background-color:#f2f2f2;'>
                                    <th style='border:1px solid #777; padding:4px; text-align:left;'>Sector</th>
                                    <th style='border:1px solid #777; padding:4px; text-align:right;'>Cantidad</th>
                                </tr>
                                {filas_sector}
                            </table>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

                except Exception as e:
                    col2.error("Error en la consulta SQL: " + str(e))

                finally:
                    conn.close()
