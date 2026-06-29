import streamlit as st
import pandas as pd
import numpy as np
import sys
import json
from pathlib import Path

# --- 1. CONFIGURACIÓN DEL PATH DE SISTEMA ---
dir_actual = Path(".").resolve()
ruta_src = (dir_actual / "src").resolve()
if ruta_src.exists() and str(ruta_src) not in sys.path:
    sys.path.insert(0, str(ruta_src))

# Importación segura del backend
try:
    from data_generator_backend import (
        modificar_columna_aleatoria,
        generar_variable_bloques_dinamicos,
        generar_variable_por_condiciones_dinamicas,
        comparar_dataframes_riesgo,
    )
except ImportError as e:
    st.error(f"Error al cargar el módulo backend desde '{ruta_src}': {e}")
    st.stop()

# --- 2. CONFIGURACIÓN DE PÁGINA Y ESTILO BBVA ---
st.set_page_config(page_title="Data Generator & Auditor BBVA", layout="wide")

st.markdown(
    """
    <style>
    :root {
        --bbva-azul-primario: #004481;
        --bbva-azul-brillante: #43a1ff;
    }
    .main .block-container { padding-top: 2rem; }
    h1, h2, h3 { color: var(--bbva-azul-primario) !important; font-family: 'Segoe UI', Arial, sans-serif; }
    
    div.stButton > button:first-child {
        background-color: #004481;
        color: white;
        border-radius: 4px;
        border: none;
        font-weight: bold;
        transition: all 0.3s ease;
    }
    div.stButton > button:first-child:hover {
        background-color: #43a1ff;
        color: white;
        box-shadow: 0px 4px 10px rgba(0, 68, 129, 0.3);
    }
    .login-box {
        padding: 2.5rem;
        border-radius: 8px;
        background-color: #f4f4f4;
        border-top: 5px solid #004481;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- 3. FLUJO DE AUTENTICACIÓN (LOGIN) ---
if "autenticado" not in st.session_state:
    st.session_state.autenticado = False

if not st.session_state.autenticado:
    st.markdown("<h1 style='text-align: center;'>🔒 Sistema de Parametrías - Risk Transformation</h1>", unsafe_allow_html=True)
    _, col_center, _ = st.columns([1, 1.5, 1])
    
    with col_center:
        st.markdown("<div class='login-box'>", unsafe_allow_html=True)
        usuario = st.text_input("Usuario", key="login_user")
        contrasena = st.text_input("Contraseña", type="password", key="login_pass")
        if st.button("Ingresar a la Plataforma"):
            if usuario == "rt_bistro" and contrasena == "parametrias":
                st.session_state.autenticado = True
                st.rerun()
            else:
                st.error("Credenciales incorrectas. Intente de nuevo.")
        st.markdown("</div>", unsafe_allow_html=True)
    st.stop()

# --- 4. INICIALIZACIÓN DEL ESTADO GLOBAL DE DATOS ---
if "df_original" not in st.session_state:
    st.session_state.df_original = None
if "df_actualizado" not in st.session_state:
    st.session_state.df_actualizado = None
if "historial_modificaciones" not in st.session_state:
    st.session_state.historial_modificaciones = set()

# --- 5. INTERFAZ PRINCIPAL DE PESTAÑAS ---
tab1, tab2, tab3 = st.tabs([
    "🛠️ Generador de Datos (P1)", 
    "📊 Comparador de Masivos (P2)", 
    "🎯 Validador de Reglas PwC (P3)"
])

# ==============================================================================
# PESTAÑA 1: GENERADOR DE DATOS
# ==============================================================================
with tab1:
    st.header("🛠️ Generación y Modificación de Datos de Muestra")
    
    st.subheader("1. Carga de Masivo Muestra")
    archivo_muestra = st.file_uploader("Sube el archivo CSV base para procesar:", type=["csv", "xlsx"], key="p1_upload")
    
    if archivo_muestra:
        if st.session_state.df_original is None:
            try:
                if archivo_muestra.name.endswith(".csv"):
                    df_cargado = pd.read_csv(archivo_muestra, dtype=str)
                else:
                    df_cargado = pd.read_excel(archivo_muestra, dtype=str)
                
                st.session_state.df_original = df_cargado.fillna("")
                st.session_state.df_actualizado = st.session_state.df_original.copy()
                st.success("¡Archivo original cargado exitosamente en texto puro!")
            except Exception as e:
                st.error(f"Error al leer el archivo: {e}")

    if st.session_state.df_actualizado is not None:
        columnas_disponibles = list(st.session_state.df_actualizado.columns)
        opciones_desplegable = ["--- Crear Nueva Variable ---"] + columnas_disponibles

        def obtener_nombre_columna(opcion_sel, texto_input):
            return texto_input.strip() if opcion_sel == "--- Crear Nueva Variable ---" else opcion_sel

        st.markdown("---")
        
        # ---------------------------------------------------------
        # Parte 2: Bloques Secuenciales 
        # ---------------------------------------------------------
        st.subheader("2. Generador de Variables String Dinámicas (Bloques)")
        c2_1, c2_2 = st.columns([1.2, 0.8])
        
        with c2_1:
            sel_col_p2 = st.selectbox("Seleccionar o Crear columna (Bloques):", opciones_desplegable, key="sel_p2")
            txt_col_p2 = st.text_input("Nombre de nueva columna (Bloques):", key="txt_p2") if sel_col_p2 == "--- Crear Nueva Variable ---" else ""
            col_final_p2 = obtener_nombre_columna(sel_col_p2, txt_col_p2)

            # Acoplado a la estructura: List[Dict[str, Any]] con llaves 'longitud' y 'opciones'
            if "lista_reglas_bloques" not in st.session_state:
                st.session_state.lista_reglas_bloques = []

            with st.form("form_bloques_estructurados"):
                st.caption("Configurar Reglas de Bloque")
                long_bloque = st.number_input("Longitud de Caracteres:", min_value=1, step=1, value=3)
                opciones_input = st.text_input("Opciones (separadas por comas):", value="070, 075, 080")
                
                if st.form_submit_button("Añadir Bloque"):
                    lista_ops = [op.strip().replace('"', '').replace("'", "") for op in opciones_input.split(",") if op.strip()]
                    if lista_ops:
                        st.session_state.lista_reglas_bloques.append({
                            "longitud": int(long_bloque),
                            "opciones": lista_ops
                        })
                    else:
                        st.warning("Debes ingresar al menos una opción.")

            c2_r1, c2_r2 = st.columns(2)
            aplicar_rango_p2 = c2_r1.checkbox("¿Acotar rango de filas (iloc)?", key="chk_rango_p2")
            rango_filas_p2 = None
            if aplicar_rango_p2:
                p2_ini = c2_r2.number_input("Fila Inicio:", min_value=0, value=0, key="p2_ini")
                p2_fin = c2_r2.number_input("Fila Fin:", min_value=0, value=len(st.session_state.df_actualizado), key="p2_fin")
                rango_filas_p2 = [int(p2_ini), int(p2_fin)]

        with c2_2:
            st.markdown("**Estructura `reglas_bloques`:**")
            st.json(st.session_state.lista_reglas_bloques)
            if st.button("🧹 Limpiar Bloques"):
                st.session_state.lista_reglas_bloques = []
                st.rerun()

        if st.button("🚀 Ejecutar Bloques", type="primary", key="btn_run_p2"):
            if not col_final_p2:
                st.error("Especifica un nombre válido para la variable.")
            elif not st.session_state.lista_reglas_bloques:
                st.error("No has añadido bloques a la lista.")
            else:
                try:
                    # Llamada directa pasando la lista nativa
                    st.session_state.df_actualizado = generar_variable_bloques_dinamicos(
                        df=st.session_state.df_actualizado, 
                        columna=col_final_p2, 
                        reglas_bloques=st.session_state.lista_reglas_bloques,
                        rango_filas=rango_filas_p2
                    )
                    st.session_state.historial_modificaciones.add(col_final_p2)
                    st.success(f"Variable '{col_final_p2}' generada con éxito.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error al ejecutar: {e}")

        st.markdown("---")

        # ---------------------------------------------------------
        # Parte 3: Generación Aleatoria
        # ---------------------------------------------------------
        st.subheader("3. Generación de Variables Generales (Aleatorios)")
        sel_col_p3 = st.selectbox("Seleccionar o Crear columna (Aleatorio):", opciones_desplegable, key="sel_p3")
        txt_col_p3 = st.text_input("Nombre de nueva columna (Aleatorio):", key="txt_p3") if sel_col_p3 == "--- Crear Nueva Variable ---" else ""
        col_final_p3 = obtener_nombre_columna(sel_col_p3, txt_col_p3)

        tipo_param = st.radio("Método de asignación:", ["Categorías Exactas", "Números Continuos/Rangos"], horizontal=True)
        opciones_finales_p3 = []

        if tipo_param == "Categorías Exactas":
            cat_input = st.text_input("Valores separados por comas (ej. '', P1, P2):", value='"", "P1", "P2"')
            opciones_finales_p3 = [c.strip().replace('"', '').replace("'", "") for c in cat_input.split(",")]
        else:
            c3_1, c3_2, c3_3 = st.columns(3)
            v_min = c3_1.number_input("Mínimo:", value=0.0)
            v_max = c3_2.number_input("Máximo:", value=1.0)
            v_step = c3_3.number_input("Paso:", value=0.1, min_value=0.001)
            opciones_finales_p3 = [str(np.round(x, 4)) for x in np.arange(v_min, v_max + v_step, v_step).tolist()]

        c3_r1, c3_r2 = st.columns(2)
        aplicar_rango_p3 = c3_r1.checkbox("¿Acotar rango de filas (iloc)?", key="chk_rango_p3")
        rango_filas_p3 = None
        if aplicar_rango_p3:
            p3_ini = c3_r2.number_input("Fila Inicio:", min_value=0, value=0, key="p3_ini")
            p3_fin = c3_r2.number_input("Fila Fin:", min_value=0, value=len(st.session_state.df_actualizado), key="p3_fin")
            rango_filas_p3 = [int(p3_ini), int(p3_fin)]

        if st.button("🚀 Ejecutar Modificación Aleatoria", type="primary", key="btn_run_p3"):
            if col_final_p3 and opciones_finales_p3:
                try:
                    st.session_state.df_actualizado = modificar_columna_aleatoria(
                        df=st.session_state.df_actualizado, 
                        columna=col_final_p3, 
                        opciones=opciones_finales_p3, 
                        rango_filas=rango_filas_p3
                    )
                    st.session_state.historial_modificaciones.add(col_final_p3)
                    st.success(f"Variable '{col_final_p3}' actualizada.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")

        st.markdown("---")

        # ---------------------------------------------------------
        # Parte 4: Condiciones
        # ---------------------------------------------------------
        st.subheader("4. Generación de Variables con Condición (Evaluación Lógica)")
        
        sel_col_p4 = st.selectbox("Seleccionar o Crear columna (Condiciones):", opciones_desplegable, key="sel_p4")
        txt_col_p4 = st.text_input("Nombre de nueva columna (Condiciones):", key="txt_p4") if sel_col_p4 == "--- Crear Nueva Variable ---" else ""
        col_final_p4 = obtener_nombre_columna(sel_col_p4, txt_col_p4)

        # Acoplado a la estructura: List[Dict[str, Any]] con llaves 'condicion' y 'valor_nuevo'
        if "lista_reglas_condiciones" not in st.session_state:
            st.session_state.lista_reglas_condiciones = []

        c4_1, c4_2 = st.columns([1.2, 0.8])
        with c4_1:
            with st.form("form_condiciones"):
                exp_logica = st.text_input("Condición string (ej: `Variables de Entrada.Segmento_f` == '11'):")
                val_salida = st.text_input("Valor asignable si cumple (`valor_nuevo`):", value="P1")
                
                if st.form_submit_button("Añadir Condición"):
                    if exp_logica.strip() and val_salida.strip():
                        st.session_state.lista_reglas_condiciones.append({
                            "condicion": exp_logica.strip(),
                            "valor_nuevo": val_salida.strip()
                        })
                    else:
                        st.warning("Ambos campos son obligatorios.")
        
        with c4_2:
            st.markdown("**Estructura `reglas`:**")
            st.json(st.session_state.lista_reglas_condiciones)
            if st.button("🧹 Limpiar Condiciones"):
                st.session_state.lista_reglas_condiciones = []
                st.rerun()

        val_defecto = st.text_input("Valor por defecto (si ninguna condición se cumple):", value="SIN_CAMBIOS")
        
        if st.button("🚀 Ejecutar Evaluación Condicional", type="primary", key="btn_run_p4"):
            if not col_final_p4:
                st.error("Especifica un nombre válido para la variable.")
            elif not st.session_state.lista_reglas_condiciones:
                st.error("No has añadido ninguna regla a la lista.")
            else:
                try:
                    # Llamada directa pasando la lista nativa
                    st.session_state.df_actualizado = generar_variable_por_condiciones_dinamicas(
                        df=st.session_state.df_actualizado, 
                        columna_destino=col_final_p4, 
                        reglas=st.session_state.lista_reglas_condiciones, 
                        valor_por_defecto=val_defecto
                    )
                    st.session_state.historial_modificaciones.add(col_final_p4)
                    st.success(f"Variable '{col_final_p4}' generada exitosamente.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Falla crítica en la ejecución: {e}")

        st.markdown("---")

        # ---------------------------------------------------------
        # Parte 5 y 6: Guardado y Visualización
        # ---------------------------------------------------------
        st.subheader("5. Guardar Cambios")
        csv_descarga = st.session_state.df_actualizado.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Descargar Dataset Modificado (CSV)",
            data=csv_descarga,
            file_name="Dataset_Masivo_Generado.csv",
            mime="text/csv"
        )
        if st.button("♻️ Reiniciar Aplicación (Borrar progreso)"):
            st.session_state.df_original = None
            st.session_state.df_actualizado = None
            st.session_state.historial_modificaciones = set()
            st.session_state.lista_reglas_bloques = []
            st.session_state.lista_reglas_condiciones = []
            st.rerun()

        st.markdown("---")
        st.subheader("6. Visualizador en Tiempo Real")
        
        def resaltar_columnas_modificadas(s):
            color = 'background-color: rgba(67, 161, 255, 0.12); font-weight: bold;'
            return [color if s.name in st.session_state.historial_modificaciones else '' for _ in s]

        st.dataframe(
            st.session_state.df_actualizado.head(100).style.apply(resaltar_columnas_modificadas, axis=0),
            use_container_width=True
        )

# ==============================================================================
# PESTAÑA 2 Y 3: COMPARADOR Y PWC
# ==============================================================================
with tab2:
    st.header("📊 Validación de diferencias entre Masivos de datos")
    
    comp_1, comp_2 = st.columns(2)
    with comp_1:
        f_orig = st.file_uploader("Cargar Masivo Base/Anterior:", type=["csv", "xlsx"], key="f_orig")
    with comp_2:
        f_nuevo = st.file_uploader("Cargar Masivo Modificado/Nuevo:", type=["csv", "xlsx"], key="f_nuevo")
        
    c2_rango = st.checkbox("Acotar análisis comparativo por un segmento de filas posicional (iloc)")
    rango_filas_comp = None
    if c2_rango:
        c2_c1, c2_c2 = st.columns(2)
        p2_ini = c2_c1.number_input("Índice Inicial:", min_value=0, value=0, key="p2_ini_comp")
        p2_fin = c2_c2.number_input("Índice Final:", min_value=0, value=1000, key="p2_fin_comp")
        rango_filas_comp = [int(p2_ini), int(p2_fin)]

    if st.button("🔎 Ejecutar Comparativa de Variación"):
        if f_orig and f_nuevo:
            df_o = pd.read_csv(f_orig, dtype=str) if f_orig.name.endswith(".csv") else pd.read_excel(f_orig, dtype=str)
            df_n = pd.read_csv(f_nuevo, dtype=str) if f_nuevo.name.endswith(".csv") else pd.read_excel(f_nuevo, dtype=str)
            
            try:
                df_variacion = comparar_dataframes_riesgo(df_o.fillna(""), df_n.fillna(""), rango_filas=rango_filas_comp)
                
                if df_variacion.empty:
                    st.success("🎉 ¡Perfecto! No se detectaron discrepancias entre los dos archivos.")
                else:
                    st.warning(f"Se identificaron desalineaciones en {len(df_variacion)} variables.")
                    st.dataframe(df_variacion.style.background_gradient(cmap="Reds", subset=["Cantidad_de_Diferencias"]), use_container_width=True)
            except Exception as e:
                st.error(f"Error en la ejecución analítica: {e}")
        else:
            st.error("Por favor suba ambos archivos para ejecutar el análisis.")

with tab3:
    st.header("🎯 Validación de condiciones de Perfil Fuerte contra PowerCurve")

    p3_1, p3_2 = st.columns(2)
    with p3_1:
        file_masivo_p3 = st.file_uploader("Cargar Masivo Original Utilizado:", type=["csv", "xlsx"], key="p3_m")
    with p3_2:
        file_pwc_p3 = st.file_uploader("Cargar Resultados de PowerCurve (PwC):", type=["csv", "xlsx"], key="p3_pwc")

    if file_masivo_p3 and file_pwc_p3:
        df_mas_p3 = pd.read_csv(file_masivo_p3, dtype=str) if file_masivo_p3.name.endswith(".csv") else pd.read_excel(file_masivo_p3, dtype=str)
        df_pwc_p3 = pd.read_csv(file_pwc_p3, dtype=str) if file_pwc_p3.name.endswith(".csv") else pd.read_excel(file_pwc_p3, dtype=str)

        df_mas_p3["INDEX_AUTO"] = df_mas_p3.index.astype(str)
        df_pwc_p3["INDEX_AUTO"] = df_pwc_p3.index.astype(str)

        st.subheader("⚙️ Configuración del Cruce (Merge/Join)")
        c3_c1, c3_c2, c3_c3 = st.columns(3)
        
        llave_m = c3_c1.selectbox("Llave Masivo Original:", options=list(df_mas_p3.columns), index=list(df_mas_p3.columns).index("INDEX_AUTO"))
        llave_p = c3_c2.selectbox("Llave Dataset PwC:", options=list(df_pwc_p3.columns), index=list(df_pwc_p3.columns).index("INDEX_AUTO"))
        tipo_join = c3_c3.selectbox("Estrategia de Join:", options=["inner", "left", "right", "outer"], index=0)

        columnas_interseccion = [c for c in df_mas_p3.columns if c in df_pwc_p3.columns and c != "INDEX_AUTO"]
        
        variables_auditar = st.multiselect(
            "Selecciona las columnas/variables específicas que deseas auditar:",
            options=columnas_interseccion,
            default=columnas_interseccion[:3] if len(columnas_interseccion) >= 3 else columnas_interseccion
        )

        if st.button("🚀 Iniciar Cruce y Auditoría de Reglas"):
            if not variables_auditar:
                st.error("Selecciona al menos una variable para auditar.")
            else:
                with st.spinner("Procesando unión indexada de estructuras en memoria..."):
                    df_pwc_renomed = df_pwc_p3.rename(columns={llave_p: llave_m})
                    
                    df_cruce_final = pd.merge(
                        df_mas_p3[[llave_m] + variables_auditar],
                        df_pwc_renomed[[llave_m] + variables_auditar],
                        on=llave_m,
                        how=tipo_join,
                        suffixes=('_masivo', '_pwc')
                    ).fillna("")

                    cols_masivo = [f"{c}_masivo" for c in variables_auditar]
                    cols_pwc = [f"{c}_pwc" for c in variables_auditar]
                    
                    df_sub_masivo = df_cruce_final[cols_masivo].rename(columns=lambda x: x.replace('_masivo', ''))
                    df_sub_pwc = df_cruce_final[cols_pwc].rename(columns=lambda x: x.replace('_pwc', ''))

                    df_res_auditoria = comparar_dataframes_riesgo(df_sub_masivo, df_sub_pwc)

                    st.subheader("📊 Resultados de la Auditoría PwC")
                    if df_res_auditoria.empty:
                        st.success("🎉 ¡Excelente! Todo el flujo lógico de PowerCurve coincide al 100% con los datos del masivo.")
                    else:
                        st.error("Se detectaron discrepancias analíticas entre el comportamiento esperado (Masivo) y la salida real de PwC:")
                        st.dataframe(df_res_auditoria, use_container_width=True)

                        csv_p3 = df_cruce_final.to_csv(index=False).encode('utf-8')
                        st.download_button(
                            label="📥 Descargar Matriz Completa (CSV)",
                            data=csv_p3,
                            file_name="Auditoria_Cruces_Masivo_vs_PwC.csv",
                            mime="text/csv"
                        )