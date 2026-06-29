import pandas as pd
import numpy as np
import re
from typing import List, Dict, Any, Optional, Union

def modificar_columna_aleatoria(
    df: pd.DataFrame, 
    columna: str, 
    opciones: List[Union[str, int, float]], \
    rango_filas: Optional[List[int]] = None
) -> pd.DataFrame:
    """
    Modifica una columna específica de un DataFrame asignando valores aleatorios
    de una lista a un rango determinado de filas.
    
    Parameters:
    -----------
    df : pd.DataFrame
        El DataFrame a modificar.
    columna : str
        El nombre de la columna que se va a alterar o crear.
    opciones : list
        Lista de valores (ej. ["", "P1", "P2"]) a elegir aleatoriamente.
    rango_filas : list, opcional
        Lista con [inicio, fin] basado en índices numéricos (posiciones). 
        Si es None o vacío, afecta a todo el DataFrame.
        
    Returns:
    --------
    pd.DataFrame
        Una copia del DataFrame con la columna modificada.
    """
    # --- GESTIÓN DE ERRORES Y VALIDACIONES DE TU MÓDULO ACTUAL ---
    if not isinstance(df, pd.DataFrame):
        raise TypeError("El parámetro 'df' debe ser un DataFrame de Pandas.")
    
    if not isinstance(opciones, list):
        raise TypeError("El parámetro 'opciones' debe ser una lista.")

    if not opciones:
        raise ValueError("La lista de opciones no puede estar vacía.")

    # Trabajamos sobre una copia segura para evitar mutaciones directas de punteros en la UI
    df_copia = df.copy()

    # --- DETERMINAR EL RANGO DE FILAS (OPERACIÓN VECTORIZADA DE TU VERSIÓN PREVIA) ---
    if rango_filas and len(rango_filas) == 2:
        inicio, fin = int(rango_filas[0]), int(rango_filas[1])
        
        # Validar consistencia del rango
        if inicio < 0 or fin > len(df_copia) or inicio >= fin:
            raise IndexError(f"El rango {rango_filas} es inválido para un DataFrame de tamaño {len(df_copia)}.")
            
        cantidad_filas = fin - inicio
        
        # Generamos los valores aleatorios exactos para ese bloque forzando strings uniformes
        valores_aleatorios = np.random.choice(opciones, size=cantidad_filas).astype(str)
        
        # Modificamos usando .iloc para evitar SettingWithCopyWarning
        if columna in df_copia.columns:
            idx_col = df_copia.columns.get_loc(columna)
            df_copia.iloc[inicio:fin, idx_col] = valores_aleatorios
        else:
            # Si la columna no existe, la creamos primero vacía y luego asignamos
            df_copia[columna] = None
            idx_col = df_copia.columns.get_loc(columna)
            df_copia.iloc[inicio:fin, idx_col] = valores_aleatorios
            
    else:
        # Si no se pasa rango, se afecta a TODO el DataFrame
        df_copia[columna] = np.random.choice(opciones, size=len(df_copia)).astype(str)
        
    return df_copia


def generar_variable_bloques_dinamicos(
    df: pd.DataFrame,
    columna: str,
    reglas_bloques: List[Dict[str, Any]],
    rango_filas: Optional[List[int]] = None
) -> pd.DataFrame:
    """Genera cadenas de texto aleatorias construidas por bloques de tamaños y opciones 
    dinámicas, y las asigna a un rango específico de filas en un DataFrame.
    """
    # --- VALIDACIONES COMPATIBLES CON TU MÓDULO ---
    if not isinstance(df, pd.DataFrame):
        raise TypeError("El parámetro 'df' debe ser un DataFrame de Pandas.")
    if not isinstance(reglas_bloques, list):
        raise TypeError("El parámetro 'reglas_bloques' debe ser una lista de diccionarios.")

    df_copia = df.copy()

    # 1. Determinar cuántas filas se van a modificar
    if rango_filas and len(rango_filas) == 2:
        inicio, fin = int(rango_filas[0]), int(rango_filas[1])
        if inicio < 0 or fin > len(df_copia) or inicio >= fin:
            raise IndexError(f"El rango de filas {rango_filas} es inválido para el DataFrame.")
        n_filas = fin - inicio
    else:
        inicio, fin = 0, len(df_copia)
        n_filas = len(df_copia)

    if n_filas == 0:
        return df_copia

    # 2. Generar las cadenas por bloques de forma eficiente
    bloques_generados = []
    
    for idx, bloque in enumerate(reglas_bloques):
        if not isinstance(bloque, dict) or "longitud" not in bloque or "opciones" not in bloque:
            raise ValueError(f"El bloque en el índice {idx} debe ser un diccionario con las llaves 'longitud' y 'opciones'.")
            
        longitud = int(bloque["longitud"])
        opciones = bloque["opciones"]
        
        if not opciones or not isinstance(opciones, list):
            raise ValueError(f"La lista de opciones del bloque {idx} no puede estar vacía y debe ser una lista.")
            
        # Elegimos aleatoriamente 'n_filas' elementos de las opciones de este bloque
        seleccion_aleatoria = np.random.choice(opciones, size=n_filas)
        
        # Aseguramos que cumplan con la longitud rellenando con ceros si es necesario (.zfill)
        seleccion_formateada = pd.Series(seleccion_aleatoria).astype(str).str.zfill(longitud).values
        
        bloques_generados.append(seleccion_formateada)
    
    # 3. Concatenar los bloques horizontalmente para formar la cadena final de cada fila
    matriz_bloques = np.column_stack(bloques_generados)
    cadenas_finales = ["".join(fila) for fila in matriz_bloques]

    # 4. Asignar los resultados al DataFrame usando .iloc de manera segura
    if columna not in df_copia.columns:
        df_copia[columna] = "" # Inicializar si no existe
        
    idx_col = df_copia.columns.get_loc(columna)
    df_copia.iloc[inicio:fin, idx_col] = cadenas_finales

    return df_copia




def generar_variable_por_condiciones_dinamicas(
    df: pd.DataFrame,
    columna_destino: str,
    reglas: List[Dict[str, Any]],
    valor_por_defecto: Any = "SIN_CAMBIOS"
) -> pd.DataFrame:
    """
    Evalúa condiciones dinámicas en un DataFrame donde todo es string.
    Convierte temporalmente a numérico las variables que se usan en comparaciones
    y asigna los resultados mediante operaciones vectorizadas de Numpy.
    """
    # --- GESTIÓN DE ERRORES Y VALIDACIONES DE TU MÓDULO ACTUAL ---
    if not isinstance(df, pd.DataFrame):
        raise TypeError("El parámetro 'df' debe ser un DataFrame de Pandas.")
    if not isinstance(reglas, list):
        raise TypeError("El parámetro 'reglas' debe ser una lista de diccionarios.")

    if not reglas:
        # Si no hay reglas, regresamos una copia limpia sin alterar
        return df.copy()

    # 1. Crear una copia temporal de trabajo para la UI y la coerción de tipos
    df_temporal = df.copy()
    df_resultado = df.copy()

    # 2. Extraer los nombres de las columnas que se mencionan en las reglas usando regex
    columnas_mencionadas = set()
    for regla in reglas:
        if not isinstance(regla, dict) or "condicion" not in regla or "valor_nuevo" not in regla:
            raise ValueError("Cada regla debe ser un diccionario con las llaves 'condicion' y 'valor_nuevo'.")
        encontradas = re.findall(r"`([^`]+)`", regla["condicion"])
        columnas_mencionadas.update(encontradas)

    # 3. CONVERSIÓN INTELIGENTE DE TU VERSIÓN PREVIA
    for col in columnas_mencionadas:
        if col in df_temporal.columns:
            try:
                # Intentamos convertir a numérico de forma limpia para permitir comparaciones (<, >, <=, >=)
                df_temporal[col] = pd.to_numeric(df_temporal[col])
            except (ValueError, TypeError):
                # Si la columna contiene texto (como segmentos o estados), se queda como string
                pass

    # 4. Evaluar las condiciones sobre el DataFrame temporalizado
    lista_condiciones = []
    lista_valores = []

    for regla in reglas:
        try:
            # Evaluar de forma veloz usando el motor 'python' compatible con backticks y espacios
            mascara_logica = df_temporal.eval(regla["condicion"], engine='python')
            lista_condiciones.append(mascara_logica)
            
            # LÓGICA ESPECIAL: Si valor_nuevo hace referencia a otra columna entre comillas invertidas,
            # extraemos el vector completo de esa columna desde el DataFrame original
            val = regla["valor_nuevo"]
            if isinstance(val, str) and val.startswith("`") and val.endswith("`"):
                col_nombre = val.replace("`", "")
                if col_nombre not in df_resultado.columns:
                    raise KeyError(f"La columna de origen '{col_nombre}' especificada en valor_nuevo no existe.")
                lista_valores.append(df_resultado[col_nombre].values)
            else:
                lista_valores.append(val)
                
        except Exception as e:
            raise ValueError(f"Error al evaluar la condición: '{regla['condicion']}'. Detalle: {e}")

    # 5. Aplicar np.select de forma rápida y asignar el resultado en el DataFrame de retorno
    # Si el valor por defecto es "SIN_CAMBIOS" y la columna ya existe, preservamos sus valores originales
    if valor_por_defecto == "SIN_CAMBIOS" and columna_destino in df_resultado.columns:
        def_val = df_resultado[columna_destino].values
    else:
        def_val = valor_por_defecto

    df_resultado[columna_destino] = np.select(lista_condiciones, lista_valores, default=def_val)

    # Forzar el casteo a string para homogeneizar los tipos de datos en la salida del generador masivo
    df_resultado[columna_destino] = df_resultado[columna_destino].astype(str)

    return df_resultado


def comparar_dataframes_riesgo(
    df_original: pd.DataFrame, 
    df_modificado: pd.DataFrame, 
    rango_filas: Optional[List[int]] = None
) -> pd.DataFrame:
    """
    Compara dos DataFrames columna por columna en un rango de filas específico,
    tratando todos los datos como strings, y devuelve una matriz de discrepancias.
    
    Parameters:
    -----------
    df_original : pd.DataFrame
        El DataFrame base original.
    df_modificado : pd.DataFrame
        El DataFrame modificado que se desea validar.
    rango_filas : list, opcional
        Lista con [inicio, fin] basado en posiciones numéricas. 
        Si es None, se compara la totalidad de los DataFrames.
        
    Returns:
    --------
    pd.DataFrame
        Matriz de resultados con las columnas: 
        ['Variable', 'Cantidad_Valores_Diferentes', 'Porcentaje_Valores_Diferentes']
    """
    
    # --- 1. VALIDACIONES INICIALES ---
    # Verificar que compartan al menos las mismas columnas a comparar
    columnas_comunes = df_original.columns.intersection(df_modificado.columns)
    if len(columnas_comunes) == 0:
        raise ValueError("Los DataFrames no comparten ninguna columna en común para ser comparada.")
        
    # --- 2. APLICAR EL RANGO DE FILAS (RECORTE) ---
    if rango_filas and len(rango_filas) == 2:
        inicio, fin = rango_filas[0], rango_filas[1]
        # Asegurar que el rango no desborde los DataFrames
        max_filas = min(len(df_original), len(df_modificado))
        if inicio < 0 or fin > max_filas or inicio >= fin:
            raise IndexError(f"El rango {rango_filas} es inválido para los DataFrames (Tamaño min: {max_filas}).")
            
        sub_df_orig = df_original.iloc[inicio:fin][columnas_comunes]
        sub_df_mod = df_modificado.iloc[inicio:fin][columnas_comunes]
    else:
        sub_df_orig = df_original[columnas_comunes]
        sub_df_mod = df_modificado[columnas_comunes]
        
    total_filas_evaluadas = len(sub_df_orig)
    if total_filas_evaluadas == 0:
        raise ValueError("No hay filas para evaluar en el rango especificado.")

    # --- 3. CONVERSIÓN A STRING Y COMPARACIÓN VECTORIZADA ---
    # Convertimos todo a string y reemplazamos valores nulos de forma homogénea para evitar falsos positivos
    # (por ejemplo, que NaN matemático no se compare correctamente con un string "NaN")
    sub_df_orig_str = sub_df_orig.astype(str).fillna("")
    sub_df_mod_str = sub_df_mod.astype(str).fillna("")

    # Creamos una matriz de booleanos (True donde sean diferentes)
    matriz_diferencias = sub_df_orig_str != sub_df_mod_str

    # --- 4. CONSTRUCCIÓN DE LA MATRIZ DE SALIDA ---
    # Sumamos los True por columna
    conteo_diferencias = matriz_diferencias.sum()
    
    # Calculamos porcentajes (redondeado a 2 decimales)
    porcentaje_diferencias = (conteo_diferencias / total_filas_evaluadas * 100).round(2)

    # Armamos el DataFrame de resultados final
    df_resultados = pd.DataFrame({
        'Variable': columnas_comunes,
        'Cantidad_Valores_Diferentes': conteo_diferencias.values,
        'Porcentaje_Valores_Diferentes': porcentaje_diferencias.values
    })

    return df_resultados