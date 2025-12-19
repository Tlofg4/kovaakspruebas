import pandas as pd
import os
from datetime import datetime

def procesar_benchmarks(file_path="benchmarks.csv"):
    """Procesa el archivo CSV de benchmarks y extrae los datos estructurados"""
    print("Leyendo:", file_path)
    df = pd.read_csv(file_path, header=0)
    print("Columnas detectadas:", df.columns.tolist()[:8])
    
    # Mapear columnas esperadas
    cols = df.columns.tolist()
    cat_col, sub_col, scen_col, prog_col = cols[0], cols[1], cols[2], cols[3]
    
    # Crear dataframe limpio
    df2 = df[[cat_col, sub_col, scen_col, prog_col]].copy()
    df2[cat_col] = df2[cat_col].ffill()
    df2[sub_col] = df2[sub_col].ffill()
    
    # Normalizar strings
    df2[scen_col] = df2[scen_col].astype(str).str.strip()
    df2[prog_col] = df2[prog_col].astype(str).str.strip()
    
    # Eliminar filas que parecen cabeceras o vacías
    mask_bad = (df2[scen_col].str.lower().isin(['scenario', '']) | 
                df2[scen_col].str.contains('Unnamed', na=False) |
                df2[scen_col].isna())
    df2_clean = df2[~mask_bad].copy()
    
    # Convertir progreso
    df2_clean[prog_col] = df2_clean[prog_col].str.replace('%', '', regex=False)
    df2_clean[prog_col] = pd.to_numeric(df2_clean[prog_col], errors='coerce')
    
    # Construir mapping manteniendo el orden original del CSV
    mapping = {}
    for idx, row in df2_clean.iterrows():
        cat = str(row[cat_col]).strip()
        sub = str(row[sub_col]).strip()
        scen = str(row[scen_col]).strip()
        prog = row[prog_col]
        
        if pd.isna(prog):
            continue
            
        mapping.setdefault(cat, [])
        mapping[cat].append({
            'categoria': cat,
            'subcategoria': sub,
            'escenario': scen,
            'progreso': prog,
            'orden_original': idx  # Mantener orden del CSV
        })
    
    return mapping

def generar_plan_experimental(mapping):
    """Genera plan manteniendo orden original del CSV y seleccionando los 4 peores por categoría"""
    
    # Obtener todas las categorías y ordenarlas por progreso promedio
    categorias_con_promedio = []
    for cat, ejercicios in mapping.items():
        if ejercicios:
            promedio = sum(e['progreso'] for e in ejercicios) / len(ejercicios)
            categorias_con_promedio.append((cat, promedio))
    
    # Ordenar categorías por promedio (de menor a mayor)
    categorias_con_promedio.sort(key=lambda x: x[1])
    
    plan_estructurado = {}
    
    for cat, _ in categorias_con_promedio:
        ejercicios = mapping[cat]
        
        # Ordenar por progreso (menor a mayor) pero mantener info del orden original
        ejercicios_ordenados_por_progreso = sorted(ejercicios, key=lambda x: x['progreso'])
        
        # Tomar los 4 peores
        peores_4 = ejercicios_ordenados_por_progreso[:4] if len(ejercicios_ordenados_por_progreso) >= 4 else ejercicios_ordenados_por_progreso
        
        # Ahora reordenar estos 4 según su orden original en el CSV
        peores_4_orden_original = sorted(peores_4, key=lambda x: x['orden_original'])
        
        plan_estructurado[cat] = peores_4_orden_original
    
    return plan_estructurado

def guardar_plan_experimental(plan_estructurado, archivo="plan_experimental.txt"):
    """Guarda el plan experimental manteniendo el orden original del CSV"""
    with open(archivo, "w", encoding="utf-8") as f:
        f.write("PLAN DE ENTRENAMIENTO EXPERIMENTAL\n")
        f.write("=" * 50 + "\n")
        f.write(f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("Los 4 ejercicios con menor progreso por categoría\n")
        f.write("Manteniendo el orden original del CSV\n\n")
        
        for cat, ejercicios in plan_estructurado.items():
            if ejercicios:
                f.write(f"{cat}:\n")
                f.write("=" * 40 + "\n\n")
                
                # Mostrar ejercicios en orden original del CSV
                for ejercicio in ejercicios:
                    prog = ejercicio['progreso']
                    nivel = "CRÍTICO" if prog <= 40 else "MEDIO" if prog <= 70 else "BUENO"
                    f.write(f"  {ejercicio['escenario']}\n")
                    f.write(f"    Subcategoría: {ejercicio['subcategoria']}\n")
                    f.write(f"    Progreso: {prog}% ({nivel})\n\n")
                
                # Agregar orden de entrenamiento recomendado (del mejor al peor)
                ejercicios_ordenados = sorted(ejercicios, key=lambda x: x['progreso'], reverse=True)
                f.write("  ORDEN DE ENTRENAMIENTO RECOMENDADO (Mejor → Peor):\n")
                f.write("  " + "-" * 50 + "\n")
                for i, ejercicio in enumerate(ejercicios_ordenados, 1):
                    prog = ejercicio['progreso']
                    f.write(f"  {i}. {ejercicio['escenario']} ({prog}%)\n")
                
                f.write("\n\n")

def ejecutar_proceso_experimental(archivo_seleccionado, base_dir=None):
    """Ejecuta el proceso experimental para un archivo específico"""
    if base_dir is None:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        base_dir = os.path.dirname(script_dir)
        
    csv_dir = os.path.join(base_dir, 'csv')
    txt_dir = os.path.join(base_dir, 'txt')
    
    ruta_csv = os.path.join(csv_dir, archivo_seleccionado)
    
    print(f"Iniciando proceso experimental para: {archivo_seleccionado}")
    
    try:
        # Procesar CSV manteniendo orden original
        mapping = procesar_benchmarks(ruta_csv)
        
        # Generar plan experimental
        plan_estructurado = generar_plan_experimental(mapping)
        
        # Generar nombre de archivo
        base_name = archivo_seleccionado.replace('.csv', '')
        plan_file = os.path.join(txt_dir, f"{base_name}_plan_experimental.txt")
        
        # Guardar plan
        guardar_plan_experimental(plan_estructurado, plan_file)
        
        print(f"\n[ÉXITO] Plan experimental guardado en: {plan_file}")
        
        # Mostrar resumen
        print("\nRESUMEN DEL PLAN EXPERIMENTAL:")
        print("=" * 50)
        for cat, ejercicios in plan_estructurado.items():
            print(f"\n{cat}: {len(ejercicios)} ejercicios")
            for i, ejercicio in enumerate(ejercicios, 1):
                print(f"  {i}. {ejercicio['escenario']} ({ejercicio['progreso']}%)")
        
        return True
        
    except Exception as e:
        print(f"\n[ERROR] {str(e)}")
        return False

def obtener_archivos_csv(csv_dir):
    """Devuelve la lista de archivos CSV disponibles"""
    return [f for f in os.listdir(csv_dir) if f.endswith('.csv')]

def main():
    """Función principal del programa experimental"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    base_dir = os.path.dirname(script_dir)
    csv_dir = os.path.join(base_dir, 'csv')
    
    csv_files = obtener_archivos_csv(csv_dir)
    
    if not csv_files:
        print(f"[ERROR] No se encontraron archivos CSV en la carpeta '{csv_dir}'")
        return
    
    print("GENERADOR DE PLAN EXPERIMENTAL")
    print("=" * 50)
    print("Este generador mantiene el orden original del CSV")
    print("y selecciona los 4 ejercicios con menor progreso por categoría\n")
    
    print("Archivos CSV disponibles:")
    for i, archivo in enumerate(csv_files, 1):
        print(f"  {i}. {archivo}")
    
    while True:
        try:
            seleccion = input(f"\nSelecciona un archivo (1-{len(csv_files)}): ").strip()
            idx = int(seleccion) - 1
            if 0 <= idx < len(csv_files):
                archivo_seleccionado = csv_files[idx]
                break
            else:
                print("[ERROR] Número fuera de rango")
        except ValueError:
            print("[ERROR] Por favor ingresa un número válido")
        except KeyboardInterrupt:
            print("\n\n[ERROR] Operación cancelada")
            return
            
    # Ejecutar proceso experimental
    ejecutar_proceso_experimental(archivo_seleccionado, base_dir)

if __name__ == "__main__":
    main()