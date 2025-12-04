import psycopg2

print("Inicio del script")

try:
    print("Intentando conectar a la base de datos...")

    # ====================================
    # Conexión a la base de datos unificada
    # ====================================
    conn = psycopg2.connect(
        host="localhost",
        database="di_comunicados",   # Base de datos correcta para ambos proyectos
        user="postgres",
        password="MySQL2025",
        options='-c client_encoding=UTF8'
    )

    print("✅ Conexión exitosa a la base de datos 'di_comunicados'")

    # ====================================
    # Prueba de consulta en la tabla base
    # ====================================
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM staging.registro;")
    resultado = cur.fetchone()
    print(f"Total de registros en staging.registro: {resultado[0]}")

    # Mostrar registros de ejemplo
    cur.execute("""
        SELECT id_reg, nis, codigo_sector, codigo_cup
        FROM staging.registro
        LIMIT 5;
    """)
    filas = cur.fetchall()

    print("\nPrimeros registros cargados:")
    for fila in filas:
        print(f"ID: {fila[0]} | NIS: {fila[1]} | SECTOR: {fila[2]} | CUP: {fila[3]}")

    # ====================================
    # Cierre de conexión
    # ====================================
    cur.close()
    conn.close()
    print("\nConexión cerrada correctamente.")

except Exception as e:
    print("❌ Ocurrió un error al conectar o ejecutar la consulta:", e)

print("Fin del script")
input("Presiona Enter para salir...")
