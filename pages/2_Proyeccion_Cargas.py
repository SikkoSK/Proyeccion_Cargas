import streamlit as st
import pandas as pd
import altair as alt
import psycopg2
import io

# ============================================
# Configuración inicial
# ============================================
st.set_page_config(page_title="Proyección de Cargas", layout="wide")
st.markdown("<h2 style='margin-bottom: 0px;'>📊 Proyección de Cargas</h2>", unsafe_allow_html=True)


# ============================================
# Conexión con PostgreSQL
# ============================================
def conectar_db():
    try:
        conn = psycopg2.connect(
            host="localhost",
            database="di_comunicados",
            user="postgres",
            password="MySQL2025",
            options='-c client_encoding=UTF8'
        )
        conn.set_client_encoding('UTF8')
        return conn
    except Exception as e:
        st.error(f"❌ Error al conectar con la base de datos: {e}")
        return None


# ============================================
# Normalización de texto de localidad
# ============================================
def normalizar_localidad(texto):
    """
    Convierte la localidad a una forma estándar:
    - Texto → string
    - Mayúsculas
    - Quita espacios al inicio/fin
    - Colapsa espacios múltiples internos
    """
    if texto is None:
        return None
    s = str(texto).upper().strip()
    partes = s.split()
    return " ".join(partes) if partes else None


# ============================================
# Lógica de proyección con orden de localidades
# ============================================
def generar_proyeccion(df_total, cantidad_objetivo, margen):
    """
    Genera la proyección de cargas aplicando:
    - Cruce NIS → sector (staging.registro)
    - Cruce sector + localidad → secuencia (staging.orden_localidad)
    - Agrupación por sector y secuencia
    - Asignación de cargas caminantes (1..N) y motorizadas (carga 99)

    Devuelve:
      - resumen_cargas: DataFrame con ID, numero_carga, cantidad, tipo_carga
      - detalle_registros: NIS + sector + localidad + numero_carga + tipo_carga
      - resumen_sector: registros por sector (+ objetivo y márgenes)
      - export_df: df_total + columna numero_carga + tipo_carga
    """
    conn = conectar_db()
    if not conn:
        return None

    try:
        # Copia de trabajo y normalización de columnas
        df = df_total.copy()
        df.columns = df.columns.str.strip().str.lower()

        if "nis" not in df.columns:
            st.error("El archivo cargado no contiene la columna 'NIS' (nis).")
            return None
        if "urb" not in df.columns:
            st.error("El archivo cargado no contiene la columna 'URB' (urb).")
            return None

        # NIS como entero
        df["nis"] = pd.to_numeric(df["nis"], errors="coerce")
        df = df.dropna(subset=["nis"])
        df["nis"] = df["nis"].astype(int)

        # Localidad (URB): cruda + normalizada
        df["urb_raw"] = df["urb"].astype(str)
        df["urb_norm"] = df["urb_raw"].apply(normalizar_localidad)

        lista_nis = df["nis"].tolist()
        if not lista_nis:
            st.warning("No hay NIS válidos en el archivo cargado.")
            return None

        # ----------------------------------------
        # Parámetros de agrupamiento
        # ----------------------------------------
        T = int(cantidad_objetivo)   # cantidad objetivo por carga caminante
        M = int(margen)              # margen de tolerancia (+/-)

        # Evitar márgenes absurdos (mayores que la propia cantidad objetivo)
        if M > T:
            M = T

        # ----------------------------------------
        # 1) Obtener sector desde staging.registro
        # ----------------------------------------
        df_reg = pd.read_sql_query(
            """
            SELECT nis, codigo_sector
            FROM staging.registro
            WHERE nis = ANY(%s);
            """,
            conn,
            params=(lista_nis,)
        )

        if df_reg.empty:
            st.warning("No se encontraron coincidencias de NIS en la tabla staging.registro.")
            return None

        df_reg.columns = df_reg.columns.str.strip().str.lower()
        df_reg["codigo_sector"] = pd.to_numeric(df_reg["codigo_sector"], errors="coerce")

        # Unir al DataFrame de trabajo
        df = df.merge(df_reg, on="nis", how="left")

        # ----------------------------------------
        # 2) Obtener orden de localidades
        # ----------------------------------------
        df_orden = pd.read_sql_query(
            """
            SELECT sector_orden, localidad_orden, secuencia
            FROM staging.orden_localidad;
            """,
            conn
        )
        df_orden.columns = df_orden.columns.str.strip().str.lower()
        df_orden["sector_orden"] = pd.to_numeric(df_orden["sector_orden"], errors="coerce")
        df_orden["localidad_orden"] = df_orden["localidad_orden"].apply(normalizar_localidad)

        # ----------------------------------------
        # 3) Cruce por sector + localidad
        # ----------------------------------------
        df["codigo_sector"] = pd.to_numeric(df["codigo_sector"], errors="coerce")

        df = df.merge(
            df_orden[["sector_orden", "localidad_orden", "secuencia"]],
            left_on=["codigo_sector", "urb_norm"],
            right_on=["sector_orden", "localidad_orden"],
            how="left"
        )

        # ----------------------------------------
        # 4) Separar grupo A (con sector y secuencia) y grupo B (resto → carga 99)
        # ----------------------------------------
        df_grupoA = df.dropna(subset=["codigo_sector", "secuencia"]).copy()
        df_grupoB = df[~df.index.isin(df_grupoA.index)].copy()

        # Inicializar columnas de resultado
        df["numero_carga"] = pd.NA
        df["tipo_carga"] = pd.NA

        # ----------------------------------------
        # 5) Asignar cargas caminantes por sector usando la secuencia
        # ----------------------------------------
        siguiente_carga = 1

        # Ordenar grupo A por sector, secuencia y NIS
        df_grupoA = df_grupoA.sort_values(
            by=["codigo_sector", "secuencia", "nis"]
        )

        for sector, df_sec in df_grupoA.groupby("codigo_sector", sort=True):
            indices = df_sec.index.to_list()
            n = len(indices)

            if n == 0:
                continue

            full = n // T       # cuántas cargas completas salen
            r = n % T           # resto del sector
            pos = 0

            # Cargas completas (Caminante)
            for _ in range(full):
                idx_carga = indices[pos:pos + T]
                df.loc[idx_carga, "numero_carga"] = siguiente_carga
                df.loc[idx_carga, "tipo_carga"] = "Caminante"
                siguiente_carga += 1
                pos += T

            # Resto del sector
            if r > 0:
                idx_rest = indices[pos:]
                # Aceptar como caminante si el resto está dentro del margen
                if T - M <= r <= T + M:
                    df.loc[idx_rest, "numero_carga"] = siguiente_carga
                    df.loc[idx_rest, "tipo_carga"] = "Caminante"
                    siguiente_carga += 1
                else:
                    # Resto considerado pequeño/grande → motorizado (99)
                    df.loc[idx_rest, "numero_carga"] = 99
                    df.loc[idx_rest, "tipo_carga"] = "Motorizado"

        # ----------------------------------------
        # 6) Grupo B completo → carga 99 (motorizado)
        # ----------------------------------------
        if not df_grupoB.empty:
            idx_b = df_grupoB.index.to_list()
            df.loc[idx_b, "numero_carga"] = 99
            df.loc[idx_b, "tipo_carga"] = "Motorizado"

        # Todo lo que aún no tenga número de carga → 99
        sin_carga = df["numero_carga"].isna()
        if sin_carga.any():
            df.loc[sin_carga, "numero_carga"] = 99
            df.loc[sin_carga, "tipo_carga"] = "Motorizado"

        # ----------------------------------------
        # 7) Construir DataFrames de salida
        # ----------------------------------------
        df_valid = df.dropna(subset=["numero_carga"]).copy()
        df_valid["numero_carga"] = df_valid["numero_carga"].astype(int)

        # Detalle por registro (para lógica interna y posible exportación)
        detalle_registros = df_valid[[
            "nis",
            "codigo_sector",
            "urb_raw",
            "numero_carga",
            "tipo_carga"
        ]].copy()

        # Resumen de cargas
        resumen_cargas = (
            detalle_registros
            .groupby("numero_carga")
            .agg(
                cantidad=("nis", "count"),
                tipo_carga=("tipo_carga", "first")
            )
            .reset_index()
            .sort_values("numero_carga")
        )

        # Agregar ID incremental (1..N) para la tabla de resumen
        resumen_cargas.insert(0, "id", range(1, len(resumen_cargas) + 1))

        # Resumen por sector (para control)
        resumen_sector = (
            detalle_registros
            .groupby("codigo_sector")
            .agg(total_registros=("nis", "count"))
            .reset_index()
            .sort_values("codigo_sector")
        )

        resumen_sector["objetivo"] = T
        resumen_sector["margen_min"] = T - M
        resumen_sector["margen_max"] = T + M

        # DataFrame exportable: df_total + numero_carga + tipo_carga
        export_df = df.copy()
        # Eliminar columnas auxiliares que no son necesarias en la exportación
        for col_to_drop in ["urb_norm", "sector_orden", "localidad_orden", "secuencia"]:
            if col_to_drop in export_df.columns:
                export_df.drop(columns=[col_to_drop], inplace=True, errors="ignore")

        return {
            "resumen_cargas": resumen_cargas,
            "detalle_registros": detalle_registros,
            "resumen_sector": resumen_sector,
            "export_df": export_df
        }

    except Exception as e:
        st.error(f"❌ Error al generar la proyección: {e}")
        return None

    finally:
        if conn:
            conn.close()


# ============================================
# CARGA DE DATOS DESDE SESSION_STATE
# ============================================
df_total = None
if "archivos_cargados" in st.session_state and st.session_state["archivos_cargados"]:
    dfs = []
    for archivo in st.session_state["archivos_cargados"]:
        try:
            df = pd.read_csv(
                io.BytesIO(archivo["contenido"]),
                delimiter="\t",
                encoding="utf-8",
                low_memory=False
            )
        except Exception as e:
            st.error(f"Error leyendo {archivo['nombre']}: {e}")
            continue

        df.columns = df.columns.str.strip().str.lower()
        df["lote"] = archivo["nombre"].replace(".txt", "")
        dfs.append(df)

    if dfs:
        df_total = pd.concat(dfs, ignore_index=True)

# Aviso si no hay datos
if df_total is None or df_total.empty:
    st.warning("No hay datos disponibles desde archivos cargados. Por favor sube archivos en el módulo 'Cargar Lotes'.")
else:
    st.info(f"Archivo(s) cargado(s) correctamente con {len(df_total)} registros.")

    # ============================================
    # Fila superior: parámetros (izq) + gráfico (der)
    # ============================================
    col1, col2 = st.columns(2)

    with col1:
        cantidad_objetivo_usuario = st.number_input(
            "Cantidad mínima por carga:",
            min_value=1,
            value=50,
            step=1,
            help="Número de registros que define una carga completa por operario."
        )

        margen_usuario = st.number_input(
            "Margen de tolerancia (+/-):",
            min_value=0,
            value=10,
            step=1,
            help="Rango de tolerancia para aceptar restos como carga caminante."
        )

        if st.button("Generar Proyección"):
            resultado = generar_proyeccion(df_total, cantidad_objetivo_usuario, margen_usuario)
            if resultado is not None:
                st.session_state["proy_resumen_cargas"] = resultado["resumen_cargas"]
                st.session_state["proy_detalle_registros"] = resultado["detalle_registros"]
                st.session_state["proy_resumen_sector"] = resultado["resumen_sector"]
                st.session_state["proy_export_df"] = resultado["export_df"]
                st.success("Proyección generada correctamente.")

    with col2:
        st.markdown("<h4>Distribución de cargas por tipo</h4>", unsafe_allow_html=True)

        if "proy_resumen_cargas" in st.session_state:
            df_res = st.session_state["proy_resumen_cargas"]

            df_grafico = (
                df_res
                .groupby("tipo_carga")
                .size()
                .reset_index(name="cantidad_cargas")
            )

            if not df_grafico.empty:
                barras = (
                    alt.Chart(df_grafico)
                    .mark_bar(size=50, cornerRadius=8)
                    .encode(
                        x=alt.X("cantidad_cargas:Q", title="Número de cargas"),
                        y=alt.Y(
                            "tipo_carga:N",
                            sort=["Caminante", "Motorizado"],
                            title=None
                        ),
                        tooltip=["tipo_carga", "cantidad_cargas"]
                    )
                    .properties(width="container", height=280)
                )

                etiquetas = (
                    alt.Chart(df_grafico)
                    .mark_text(
                        align="left",
                        baseline="middle",
                        dx=5,
                        fontWeight="bold"
                    )
                    .encode(
                        x="cantidad_cargas:Q",
                        y="tipo_carga:N",
                        text="cantidad_cargas:Q"
                    )
                )

                grafico = (barras + etiquetas).configure_view(strokeWidth=0)
                st.altair_chart(grafico, use_container_width=True)
            else:
                st.info("No hay datos para graficar todavía.")
        else:
            st.markdown(
                "<div style='text-align:center; margin-top:50px; color:gray;'>"
                "Genere una proyección para ver el gráfico."
                "</div>",
                unsafe_allow_html=True
            )

    # ============================================
    # Fila inferior: resumen (izq) + detalle por sector (der)
    # ============================================
    col3, col4 = st.columns(2)

    with col3:
        st.subheader("📋 Resumen de cargas generadas")
        if "proy_resumen_cargas" in st.session_state:
            st.dataframe(
                st.session_state["proy_resumen_cargas"],
                use_container_width=True
            )

            st.markdown(
                "<small>Nota: La carga <b>99</b> se utiliza como agrupación "
                "de cargas motorizadas (restos y registros sin orden definido).</small>",
                unsafe_allow_html=True
            )

            st.markdown("### 📤 Exportar detalle completo")

            if "proy_export_df" in st.session_state:
                # Convertir a Excel en memoria
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
                    st.session_state["proy_export_df"].to_excel(
                        writer, index=False, sheet_name="Proyeccion"
                    )
                datos_excel = output.getvalue()

                st.download_button(
                    label="📂 Descargar Proyección",
                    data=datos_excel,
                    file_name="proyeccion_cargas.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
            else:
                st.info("No hay datos exportables.")
        else:
            st.info("Aún no se ha generado ninguna proyección.")

    with col4:
        st.subheader("📌 Detalle por sector (cantidad de registros)")
        if "proy_resumen_sector" in st.session_state:
            df_sec = st.session_state["proy_resumen_sector"]
            if not df_sec.empty:
                st.dataframe(df_sec, use_container_width=True)
            else:
                st.info("No hay información de sectores disponible.")
        else:
            st.info("Genere una proyección para ver el detalle por sector.")
