import pandas as pd
import random
import os
from datetime import datetime, timedelta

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
    
    # Construir mapping
    mapping = {}
    for _, row in df2_clean.iterrows():
        cat = str(row[cat_col]).strip()
        sub = str(row[sub_col]).strip()
        scen = str(row[scen_col]).strip()
        prog = row[prog_col]
        
        if pd.isna(prog):
            continue
            
        mapping.setdefault(cat, {})
        mapping[cat].setdefault(sub, [])
        mapping[cat][sub].append((scen, prog))
    
    return mapping

def clasificar_escenarios(mapping):
    """Clasifica escenarios por dificultad basado en el progreso"""
    escenarios_clasificados = {}
    
    for cat, subs in mapping.items():
        escenarios_clasificados[cat] = {
            'peores': [],      # 0-40%
            'medios': [],      # 41-70%
            'mejores': [],     # 71-100%+
            'todos_ordenados': []  # Todos en orden CSV
        }
        
        for sub, scenarios in subs.items():
            for scen, prog in scenarios:
                item = {
                    'categoria': cat,
                    'subcategoria': sub,
                    'escenario': scen,
                    'progreso': prog
                }
                
                # Agregar a todos (mantiene orden CSV)
                escenarios_clasificados[cat]['todos_ordenados'].append(item)
                
                if prog <= 40:
                    escenarios_clasificados[cat]['peores'].append(item)
                elif prog <= 70:
                    escenarios_clasificados[cat]['medios'].append(item)
                else:
                    escenarios_clasificados[cat]['mejores'].append(item)
    
    return escenarios_clasificados

def generar_rutina_diaria(escenarios_clasificados, dia_numero):
    """Genera una rutina diaria enfocada en los peores escenarios"""
    categorias = list(escenarios_clasificados.keys())
    
    if not categorias:
        return None
    
    # Seleccionar categoría para el día (rotar sin repetir)
    categoria_dia = categorias[dia_numero % len(categorias)]
    escenarios_cat = escenarios_clasificados[categoria_dia]
    
    rutina = {
        'dia': dia_numero + 1,
        'categoria': categoria_dia,
        'ejercicios': []
    }
    
    # Priorizar peores escenarios (70% del tiempo)
    peores = escenarios_cat['peores'].copy()
    medios = escenarios_cat['medios'].copy()
    mejores = escenarios_cat['mejores'].copy()
    
    # Mezclar para variedad
    random.shuffle(peores)
    random.shuffle(medios)
    random.shuffle(mejores)
    
    # Construir rutina con enfoque en peores
    ejercicios_totales = 8  # Número de ejercicios por día
    
    # 60% peores escenarios
    num_peores = min(int(ejercicios_totales * 0.6), len(peores))
    rutina['ejercicios'].extend(peores[:num_peores])
    
    # 30% medios
    num_medios = min(int(ejercicios_totales * 0.3), len(medios))
    rutina['ejercicios'].extend(medios[:num_medios])
    
    # 10% mejores (para mantener confianza)
    num_mejores = min(ejercicios_totales - len(rutina['ejercicios']), len(mejores))
    rutina['ejercicios'].extend(mejores[:num_mejores])
    
    # Si no hay suficientes ejercicios, completar con lo que haya
    while len(rutina['ejercicios']) < ejercicios_totales:
        todos_disponibles = peores + medios + mejores
        if not todos_disponibles:
            break
        rutina['ejercicios'].append(random.choice(todos_disponibles))
    
    return rutina

def generar_plan_semanal(escenarios_clasificados, dias=7):
    """Genera un plan de entrenamiento para varios días"""
    plan = []
    
    for dia in range(dias):
        rutina = generar_rutina_diaria(escenarios_clasificados, dia)
        if rutina:
            plan.append(rutina)
    
    return plan

def mostrar_rutina(rutina):
    """Muestra una rutina de forma legible"""
    print(f"\n=== DÍA {rutina['dia']} - CATEGORÍA: {rutina['categoria']} ===")
    print(f"Ejercicios programados: {len(rutina['ejercicios'])}")
    
    for i, ejercicio in enumerate(rutina['ejercicios'], 1):
        prog = ejercicio['progreso']
        nivel = "CRÍTICO" if prog <= 40 else "MEDIO" if prog <= 70 else "BUENO"
        print(f"{i:2d}. {ejercicio['escenario']}")
        print(f"    Subcategoría: {ejercicio['subcategoria']}")
        print(f"    Progreso: {prog}% {nivel}")

def guardar_plan(plan, archivo="plan_entrenamiento.txt", escenarios_clasificados=None):
    """Guarda el plan de entrenamiento en un archivo"""
    with open(archivo, "w", encoding="utf-8") as f:
        f.write("PLAN DE ENTRENAMIENTO PERSONALIZADO\n")
        f.write("=" * 50 + "\n")
        f.write(f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        # Si se proporcionan escenarios clasificados, generar plan estructurado
        if escenarios_clasificados:
            # Calcular progreso promedio por categoría y ordenar
            categorias_con_promedio = []
            for cat, niveles in escenarios_clasificados.items():
                todos = niveles['todos_ordenados']
                if todos:
                    promedio = sum(e['progreso'] for e in todos) / len(todos)
                    categorias_con_promedio.append((cat, promedio))
            
            # Ordenar categorías por promedio (de menor a mayor)
            categorias_con_promedio.sort(key=lambda x: x[1])
            categorias_ordenadas = [cat for cat, _ in categorias_con_promedio]
            
            # Mostrar las 4 categorías con los 4 peores escenarios de cada una
            for cat in categorias_ordenadas:
                # Obtener escenarios y ordenar por progreso (menor a mayor)
                todos = escenarios_clasificados[cat]['todos_ordenados']
                todos_ordenados = sorted(todos, key=lambda x: x['progreso'])
                
                # Tomar los primeros 4 (menor puntuación)
                peores_4 = todos_ordenados[:4] if len(todos_ordenados) >= 4 else todos_ordenados
                
                if peores_4:
                    f.write(f"{cat}:\n")
                    f.write("=" * 40 + "\n\n")
                    for ejercicio in peores_4:
                        prog = ejercicio['progreso']
                        nivel = "CRÍTICO" if prog <= 40 else "MEDIO" if prog <= 70 else "BUENO"
                        f.write(f"  {ejercicio['escenario']}\n")
                        f.write(f"    Subcategoría: {ejercicio['subcategoria']}\n")
                        f.write(f"    Progreso: {prog}% ({nivel})\n\n")
                    
                    f.write("\n")
        else:
            # Plan original (por si acaso)
            for rutina in plan:
                f.write(f"DÍA {rutina['dia']} - CATEGORÍA: {rutina['categoria']}\n")
                f.write("-" * 40 + "\n")
                
                for i, ejercicio in enumerate(rutina['ejercicios'], 1):
                    prog = ejercicio['progreso']
                    nivel = "CRÍTICO" if prog <= 40 else "MEDIO" if prog <= 70 else "BUENO"
                    f.write(f"{i:2d}. {ejercicio['escenario']}\n")
                    f.write(f"    Subcategoría: {ejercicio['subcategoria']}\n")
                    f.write(f"    Progreso: {prog}% ({nivel})\n\n")
                
                f.write("\n")

def guardar_todos_escenarios(escenarios_clasificados, archivo="todos_escenarios_ordenados.txt"):
    """Guarda todos los escenarios ordenados por categoría y progreso"""
    with open(archivo, "w", encoding="utf-8") as f:
        f.write("TODOS LOS ESCENARIOS - ORDENADOS POR CATEGORIA Y PROGRESO\n")
        f.write("=" * 60 + "\n")
        f.write(f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("Del peor al mejor porcentaje (%)\n\n")
        
        # Recopilar todos los escenarios por categoría
        for cat, niveles in escenarios_clasificados.items():
            todos = niveles['peores'] + niveles['medios'] + niveles['mejores']
            
            if not todos:
                continue
            
            # Ordenar por progreso (de menor a mayor)
            todos_ordenados = sorted(todos, key=lambda x: x['progreso'])
            
            f.write(f"\n{cat.upper()}\n")
            f.write("-" * 60 + "\n")
            
            # Agrupar por subcategoría
            subcategorias = {}
            for item in todos_ordenados:
                sub = item['subcategoria']
                if sub not in subcategorias:
                    subcategorias[sub] = []
                subcategorias[sub].append(item)
            
            # Escribir por subcategoría
            for sub, items in subcategorias.items():
                f.write(f"\n{sub}:\n")
                for item in items:
                    prog = item['progreso']
                    nivel = "CRÍTICO" if prog <= 40 else "MEDIO" if prog <= 70 else "BUENO"
                    f.write(f"  {prog:5.1f}% [{nivel:8s}] - {item['escenario']}\n")
        
        # Resumen general
        f.write("\n\n" + "=" * 60 + "\n")
        f.write("RESUMEN POR CATEGORIA\n")
        f.write("=" * 60 + "\n")
        
        for cat, niveles in escenarios_clasificados.items():
            todos = niveles['peores'] + niveles['medios'] + niveles['mejores']
            if todos:
                progresos = [x['progreso'] for x in todos]
                min_prog = min(progresos)
                max_prog = max(progresos)
                f.write(f"{cat}: {min_prog:.1f}% - {max_prog:.1f}%\n")
        
        # Escenarios más críticos
        f.write("\n" + "=" * 60 + "\n")
        f.write("ESCENARIOS MAS CRITICOS (< 40%)\n")
        f.write("=" * 60 + "\n")
        
        todos_criticos = []
        for cat, niveles in escenarios_clasificados.items():
            todos_criticos.extend(niveles['peores'])
        
        todos_criticos_ordenados = sorted(todos_criticos, key=lambda x: x['progreso'])
        
        for item in todos_criticos_ordenados:
            f.write(f"  {item['progreso']:5.1f}% - {item['escenario']}\n")
            f.write(f"           ({item['categoria']} - {item['subcategoria']})\n")
        
        # Los mejores 2 de cada categoría
        f.write("\n" + "=" * 60 + "\n")
        f.write("LOS MEJORES 2 DE CADA CATEGORIA\n")
    
    if not categorias:
        return None
    
    # Seleccionar categoría para el día (rotar sin repetir)
    categoria_dia = categorias[dia_numero % len(categorias)]
    escenarios_cat = escenarios_clasificados[categoria_dia]
    
    rutina = {
        'dia': dia_numero + 1,
        'categoria': categoria_dia,
        'ejercicios': []
    }
    
    # Priorizar peores escenarios (70% del tiempo)
    peores = escenarios_cat['peores'].copy()
    medios = escenarios_cat['medios'].copy()
    mejores = escenarios_cat['mejores'].copy()
    
    # Mezclar para variedad
    random.shuffle(peores)
    random.shuffle(medios)
    random.shuffle(mejores)
    
    # Construir rutina con enfoque en peores
    ejercicios_totales = 8  # Número de ejercicios por día
    
    # 60% peores escenarios
    num_peores = min(int(ejercicios_totales * 0.6), len(peores))
    rutina['ejercicios'].extend(peores[:num_peores])
    
    # 30% medios
    num_medios = min(int(ejercicios_totales * 0.3), len(medios))
    rutina['ejercicios'].extend(medios[:num_medios])
    
    # 10% mejores (para mantener confianza)
    num_mejores = min(ejercicios_totales - len(rutina['ejercicios']), len(mejores))
    rutina['ejercicios'].extend(mejores[:num_mejores])
    
    # Si no hay suficientes ejercicios, completar con lo que haya
    while len(rutina['ejercicios']) < ejercicios_totales:
        todos_disponibles = peores + medios + mejores
        if not todos_disponibles:
            break
        rutina['ejercicios'].append(random.choice(todos_disponibles))
    
    return rutina

def generar_plan_semanal(escenarios_clasificados, dias=7):
    """Genera un plan de entrenamiento para varios días"""
    plan = []
    
    for dia in range(dias):
        rutina = generar_rutina_diaria(escenarios_clasificados, dia)
        if rutina:
            plan.append(rutina)
    
    return plan

def mostrar_rutina(rutina):
    """Muestra una rutina de forma legible"""
    print(f"\n=== DÍA {rutina['dia']} - CATEGORÍA: {rutina['categoria']} ===")
    print(f"Ejercicios programados: {len(rutina['ejercicios'])}")
    
    for i, ejercicio in enumerate(rutina['ejercicios'], 1):
        prog = ejercicio['progreso']
        nivel = "CRÍTICO" if prog <= 40 else "MEDIO" if prog <= 70 else "BUENO"
        print(f"{i:2d}. {ejercicio['escenario']}")
        print(f"    Subcategoría: {ejercicio['subcategoria']}")
        print(f"    Progreso: {prog}% {nivel}")

def guardar_plan(plan, archivo="plan_entrenamiento.txt", escenarios_clasificados=None):
    """Guarda el plan de entrenamiento en un archivo"""
    with open(archivo, "w", encoding="utf-8") as f:
        f.write("PLAN DE ENTRENAMIENTO PERSONALIZADO\n")
        f.write("=" * 50 + "\n")
        f.write(f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        # Si se proporcionan escenarios clasificados, generar plan estructurado
        if escenarios_clasificados:
            # Calcular progreso promedio por categoría y ordenar
            categorias_con_promedio = []
            for cat, niveles in escenarios_clasificados.items():
                todos = niveles['todos_ordenados']
                if todos:
                    promedio = sum(e['progreso'] for e in todos) / len(todos)
                    categorias_con_promedio.append((cat, promedio))
            
            # Ordenar categorías por promedio (de menor a mayor)
            categorias_con_promedio.sort(key=lambda x: x[1])
            categorias_ordenadas = [cat for cat, _ in categorias_con_promedio]
            
            # Mostrar las 4 categorías con los 4 peores escenarios de cada una
            for cat in categorias_ordenadas:
                # Obtener escenarios y ordenar por progreso (menor a mayor)
                todos = escenarios_clasificados[cat]['todos_ordenados']
                todos_ordenados = sorted(todos, key=lambda x: x['progreso'])
                
                # Tomar los primeros 4 (menor puntuación)
                peores_4 = todos_ordenados[:4] if len(todos_ordenados) >= 4 else todos_ordenados
                
                if peores_4:
                    f.write(f"{cat}:\n")
                    f.write("=" * 40 + "\n\n")
                    for ejercicio in peores_4:
                        prog = ejercicio['progreso']
                        nivel = "CRÍTICO" if prog <= 40 else "MEDIO" if prog <= 70 else "BUENO"
                        f.write(f"  {ejercicio['escenario']}\n")
                        f.write(f"    Subcategoría: {ejercicio['subcategoria']}\n")
                        f.write(f"    Progreso: {prog}% ({nivel})\n\n")
                    
                    f.write("\n")
        else:
            # Plan original (por si acaso)
            for rutina in plan:
                f.write(f"DÍA {rutina['dia']} - CATEGORÍA: {rutina['categoria']}\n")
                f.write("-" * 40 + "\n")
                
                for i, ejercicio in enumerate(rutina['ejercicios'], 1):
                    prog = ejercicio['progreso']
                    nivel = "CRÍTICO" if prog <= 40 else "MEDIO" if prog <= 70 else "BUENO"
                    f.write(f"{i:2d}. {ejercicio['escenario']}\n")
                    f.write(f"    Subcategoría: {ejercicio['subcategoria']}\n")
                    f.write(f"    Progreso: {prog}% ({nivel})\n\n")
                
                f.write("\n")

def guardar_todos_escenarios(escenarios_clasificados, archivo="todos_escenarios_ordenados.txt"):
    """Guarda todos los escenarios ordenados por categoría y progreso"""
    with open(archivo, "w", encoding="utf-8") as f:
        f.write("TODOS LOS ESCENARIOS - ORDENADOS POR CATEGORIA Y PROGRESO\n")
        f.write("=" * 60 + "\n")
        f.write(f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("Del peor al mejor porcentaje (%)\n\n")
        
        # Recopilar todos los escenarios por categoría
        for cat, niveles in escenarios_clasificados.items():
            todos = niveles['peores'] + niveles['medios'] + niveles['mejores']
            
            if not todos:
                continue
            
            # Ordenar por progreso (de menor a mayor)
            todos_ordenados = sorted(todos, key=lambda x: x['progreso'])
            
            f.write(f"\n{cat.upper()}\n")
            f.write("-" * 60 + "\n")
            
            # Agrupar por subcategoría
            subcategorias = {}
            for item in todos_ordenados:
                sub = item['subcategoria']
                if sub not in subcategorias:
                    subcategorias[sub] = []
                subcategorias[sub].append(item)
            
            # Escribir por subcategoría
            for sub, items in subcategorias.items():
                f.write(f"\n{sub}:\n")
                for item in items:
                    prog = item['progreso']
                    nivel = "CRÍTICO" if prog <= 40 else "MEDIO" if prog <= 70 else "BUENO"
                    f.write(f"  {prog:5.1f}% [{nivel:8s}] - {item['escenario']}\n")
        
        # Resumen general
        f.write("\n\n" + "=" * 60 + "\n")
        f.write("RESUMEN POR CATEGORIA\n")
        f.write("=" * 60 + "\n")
        
        for cat, niveles in escenarios_clasificados.items():
            todos = niveles['peores'] + niveles['medios'] + niveles['mejores']
            if todos:
                progresos = [x['progreso'] for x in todos]
                min_prog = min(progresos)
                max_prog = max(progresos)
                f.write(f"{cat}: {min_prog:.1f}% - {max_prog:.1f}%\n")
        
        # Escenarios más críticos
        f.write("\n" + "=" * 60 + "\n")
        f.write("ESCENARIOS MAS CRITICOS (< 40%)\n")
        f.write("=" * 60 + "\n")
        
        todos_criticos = []
        for cat, niveles in escenarios_clasificados.items():
            todos_criticos.extend(niveles['peores'])
        
        todos_criticos_ordenados = sorted(todos_criticos, key=lambda x: x['progreso'])
        
        for item in todos_criticos_ordenados:
            f.write(f"  {item['progreso']:5.1f}% - {item['escenario']}\n")
            f.write(f"           ({item['categoria']} - {item['subcategoria']})\n")
        
        # Los mejores 2 de cada categoría
        f.write("\n" + "=" * 60 + "\n")
        f.write("LOS MEJORES 2 DE CADA CATEGORIA\n")
        f.write("=" * 60 + "\n")
        
        for cat, niveles in escenarios_clasificados.items():
            todos = niveles['peores'] + niveles['medios'] + niveles['mejores']
            if todos:
                # Ordenar por progreso (de mayor a menor)
                todos_ordenados = sorted(todos, key=lambda x: x['progreso'], reverse=True)
                # Tomar los mejores 2
                mejores_2 = todos_ordenados[:2]
                
                f.write(f"\n{cat}:\n")
                for item in mejores_2:
                    prog = item['progreso']
                    nivel = "CRÍTICO" if prog <= 40 else "MEDIO" if prog <= 70 else "BUENO"
                    f.write(f"  {prog:5.1f}% [{nivel:8s}] - {item['escenario']}\n")
                    f.write(f"           ({item['subcategoria']})\n")

def obtener_archivos_csv(csv_dir):
    """Devuelve la lista de archivos CSV disponibles"""
    return [f for f in os.listdir(csv_dir) if f.endswith('.csv')]

def ejecutar_proceso(archivo_seleccionado, base_dir=None):
    """
    Ejecuta el proceso de generación de rutina para un archivo específico.
    Retorna un diccionario con los resultados para la interfaz.
    """
    if base_dir is None:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        base_dir = os.path.dirname(script_dir)
        
    csv_dir = os.path.join(base_dir, 'csv')
    txt_dir = os.path.join(base_dir, 'txt')
    
    ruta_csv = os.path.join(csv_dir, archivo_seleccionado)
    
    # Capturar logs en una lista
    logs = []
    def log(msg):
        logs.append(msg)
        print(msg)

    log(f"Iniciando proceso para: {archivo_seleccionado}")
    
    try:
        mapping = procesar_benchmarks(ruta_csv)
    except Exception as e:
        return {'success': False, 'error': str(e), 'logs': logs}
    
    # Clasificar escenarios
    escenarios_clasificados = clasificar_escenarios(mapping)
    
    # Generar plan semanal
    plan = generar_plan_semanal(escenarios_clasificados, dias=7)
    
    # Generar nombres de archivos basados en el CSV seleccionado
    base_name = archivo_seleccionado.replace('.csv', '')
    plan_file = os.path.join(txt_dir, f"{base_name}_plan.txt")
    todos_file = os.path.join(txt_dir, f"{base_name}_todos_escenarios.txt")
    
    # Guardar archivos
    try:
        guardar_plan(plan, plan_file, escenarios_clasificados)
        guardar_todos_escenarios(escenarios_clasificados, todos_file)
    except Exception as e:
        return {'success': False, 'error': f'Error guardando archivos: {str(e)}', 'logs': logs}
    
    # Calcular estadísticas
    stats = {}
    for categoria, data in escenarios_clasificados.items():
        criticos = len(data['peores'])
        medios = len(data['medios'])
        buenos = len(data['mejores'])
        stats[categoria] = {
            'criticos': criticos,
            'medios': medios,
            'buenos': buenos
        }
    
    return {
        'success': True,
        'plan': plan,
        'stats': stats,
        'files': {
            'plan': plan_file,
            'todos': todos_file
        },
        'logs': logs
    }
    
def main():
    """Función principal del programa"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    base_dir = os.path.dirname(script_dir)
    csv_dir = os.path.join(base_dir, 'csv')
    
    csv_files = obtener_archivos_csv(csv_dir)
    
    if not csv_files:
        print(f"[ERROR] No se encontraron archivos CSV en la carpeta '{csv_dir}'")
        return
    
    print("\nArchivos CSV disponibles:")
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
            
    # Ejecutar usando la nueva función
    resultado = ejecutar_proceso(archivo_seleccionado, base_dir)
    
    if resultado['success']:
        print("\nESTADÍSTICAS POR CATEGORÍA:")
        for cat, s in resultado['stats'].items():
            print(f"\n{cat}:")
            print(f"  Críticos (<=40%): {s['criticos']}")
            print(f"  Medios (41-70%): {s['medios']}")
            print(f"  Buenos (>=71%): {s['buenos']}")
            
        print(f"\nPLAN DE ENTRENAMIENTO (7 DÍAS)")
        print("=" * 50)
        for rutina in resultado['plan']:
            mostrar_rutina(rutina)
            
        print(f"\n[GUARDADO] Plan guardado en: {resultado['files']['plan']}")
        print(f"[GUARDADO] Todos los escenarios guardados en: {resultado['files']['todos']}")
    else:
        print(f"\n[ERROR] {resultado.get('error')}")

if __name__ == "__main__":
    main()